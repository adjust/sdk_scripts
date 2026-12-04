#!/usr/bin/env python3
import sys
sys.dont_write_bytecode = True

import argparse, glob, os, plistlib, subprocess, tempfile, zipfile
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from utils import *

set_log_tag('COCOS2DX-SDK')

ROOT = root_dir()
ANDROID_SDK = f'{ROOT}/ext/android/sdk/Adjust'
ANDROID_PROXY = f'{ROOT}/ext/android/proxy'
IOS_SDK = f'{ROOT}/ext/ios/sdk'

# lowest iOS version Xcode 27 still builds for
IOS_DEPLOYMENT_TARGET = '15.0'

APPS = {
    'example-app': f'{ROOT}/example/Classes',
    'test-app': f'{ROOT}/test/app/Classes',
}
# libraries the test library needs next to it
TEST_JARS = ['adjust-test-library.jar', 'adjust-test-options.jar', 'gson-2.8.6.jar',
             'Java-WebSocket-1.5.1.jar', 'slf4j-api-1.7.30.jar', 'slf4j-simple-1.7.30.jar']


def java_env():
    # the native Android SDK builds with Java 17
    env = dict(os.environ)
    env['JAVA_HOME'] = output(['/usr/libexec/java_home', '-v', '17'])
    return env


def android_home():
    path = os.environ.get('ANDROID_HOME') or os.path.expanduser('~/Library/Android/sdk')
    require_dir(path)
    return path


def inject_proxies(jar, package, libs):
    # compile the Java classes which call back into C++ and add them to the jar
    env = java_env()
    android_jar = sorted(glob.glob(f'{android_home()}/platforms/android-*/android.jar'))[-1]
    with tempfile.TemporaryDirectory() as tmp:
        run([f'{env["JAVA_HOME"]}/bin/javac', '-nowarn', '--release', '8', '-cp', ':'.join(libs + [android_jar]),
             '-d', tmp] + sorted(glob.glob(f'{ANDROID_PROXY}/com/adjust/{package}/*.java')), env=env)
        change_dir(tmp)
        run([f'{env["JAVA_HOME"]}/bin/jar', 'uf', jar] + sorted(glob.glob(f'com/adjust/{package}/*.class')), env=env)


def build_android(target, mode):
    require_dir(ANDROID_SDK)
    change_dir(ANDROID_SDK)
    if target == 'sdk':
        info(f'Building Android SDK ({mode}) ...')
        run(['./gradlew', f':sdk-core:adjustCoreAar{mode.capitalize()}'], env=java_env())
        out = f'{ROOT}/libs/android/adjust-android.aar'
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(f'{ANDROID_SDK}/sdk-core/build/libs/adjust-sdk-{mode}.aar') as aar:
                aar.extractall(tmp)
            inject_proxies(f'{tmp}/classes.jar', 'sdk', [f'{tmp}/classes.jar'])
            with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as aar:
                for folder, _, files in os.walk(tmp):
                    for name in files:
                        path = os.path.join(folder, name)
                        aar.write(path, os.path.relpath(path, tmp))
        info(f'Written {out}')
        return
    info(f'Building Android {target} ...')
    run(['./gradlew', f':tests:{target}:assembleDebug'], env=java_env())
    out = f'{ROOT}/test/libs/android/adjust-{target}.jar'
    copy_file(f'{ANDROID_SDK}/tests/{target}/build/intermediates/aar_main_jar/debug/syncDebugLibJars/classes.jar', out)
    if target == 'test-library':
        inject_proxies(out, 'test', [out])
    info(f'Written {out}')


def build_ios(target):
    require_dir(IOS_SDK)
    info(f'Building iOS {target} ...')
    change_dir(IOS_SDK)
    with tempfile.TemporaryDirectory() as tmp:
        # the native project is still on iOS 12.0, which Xcode 27 rejects
        xcconfig = f'{tmp}/deployment.xcconfig'
        with open(xcconfig, 'w') as f:
            f.write(f'IPHONEOS_DEPLOYMENT_TARGET = {IOS_DEPLOYMENT_TARGET}\n')
        flag = '-fs' if target == 'sdk' else '-test'
        run(['./scripts/build_frameworks.sh', flag, '-ios'], env={**os.environ, 'XCODE_XCCONFIG_FILE': xcconfig})
    if target == 'sdk':
        built = f'{IOS_SDK}/sdk_distribution/frameworks-static/AdjustSdk-iOS-Static-framework/AdjustSdk.framework'
        out = f'{ROOT}/libs/ios/AdjustSdk.framework'
    else:
        built = f'{IOS_SDK}/sdk_distribution/test-static-framework-device/AdjustTestLibrary.framework'
        out = f'{ROOT}/test/libs/ios/AdjustTestLibrary.framework'
    remove_dir(out)
    run(['cp', '-R', built, out])
    info(f'Written {out}')


def copy_sources(target, app):
    info(f'Copying the SDK and the {target} classes into {app} ...')
    remove_dir(f'{app}/Classes/Adjust')
    run(['cp', '-R', f'{ROOT}/src/', f'{app}/Classes/Adjust'])
    if target != 'test-app':
        remove_dir(f'{app}/Classes/Adjust/test')
    run(['cp', '-R', f'{APPS[target]}/', f'{app}/Classes'])


def run_android(target, app):
    libs = f'{app}/proj.android/app/libs'
    copy_file(f'{ROOT}/libs/android/adjust-android.aar', f'{libs}/adjust-android.aar')
    if target == 'test-app':
        for jar in TEST_JARS:
            copy_file(f'{ROOT}/test/libs/android/{jar}', f'{libs}/{jar}')
    info('Building the app ...')
    change_dir(f'{app}/proj.android')
    run(['./gradlew', 'assembleDebug'], env=java_env())
    apk = sorted(glob.glob(f'{app}/proj.android/app/build/outputs/apk/debug/*.apk'), key=os.path.getmtime)[-1]
    aapt = sorted(glob.glob(f'{android_home()}/build-tools/*/aapt2'))[-1]
    package = output([aapt, 'dump', 'packagename', apk])
    run(['adb', 'uninstall', package], allow_failure=True)
    run(['adb', 'install', '-r', apk])
    run(['adb', 'shell', 'monkey', '-p', package, '-c', 'android.intent.category.LAUNCHER', '1'])


def run_ios(target, app):
    frameworks = [f'{ROOT}/libs/ios/AdjustSdk.framework']
    if target == 'test-app':
        frameworks.append(f'{ROOT}/test/libs/ios/AdjustTestLibrary.framework')
    for framework in frameworks:
        out = f'{app}/proj.ios_mac/ios/{os.path.basename(framework)}'
        remove_dir(out)
        run(['cp', '-R', framework, out])
    device = connected_ios_device()
    team = apple_development_team()
    if not device or not team:
        error('No connected iOS device or no Apple Development certificate found.')
        sys.exit(1)
    project = glob.glob(f'{app}/proj.ios_mac/*.xcodeproj')[0]
    name = os.path.basename(project)[:-len('.xcodeproj')]
    derived = f'{app}/proj.ios_mac/build/DerivedData'
    info('Building the app ...')
    run(['xcodebuild', '-project', project, '-scheme', f'{name}-mobile', '-configuration', 'Debug', '-sdk', 'iphoneos',
         '-destination', 'generic/platform=iOS', '-derivedDataPath', derived, '-allowProvisioningUpdates',
         'CODE_SIGN_STYLE=Automatic', f'DEVELOPMENT_TEAM={team}', f'IPHONEOS_DEPLOYMENT_TARGET={IOS_DEPLOYMENT_TARGET}',
         'build'])
    bundle = f'{derived}/Build/Products/Debug-iphoneos/{name}-mobile.app'
    with open(f'{bundle}/Info.plist', 'rb') as f:
        bundle_id = plistlib.load(f)['CFBundleIdentifier']
    info(f'Installing and launching on {device} ...')
    run(['xcrun', 'devicectl', 'device', 'install', 'app', '--device', device, bundle])
    run(['xcrun', 'devicectl', 'device', 'process', 'launch', '--terminate-existing', '--device', device, bundle_id])


def main():
    parser = argparse.ArgumentParser(
        description='Build the Adjust Cocos2d-x SDK native libraries and run the example and test apps.',
        epilog='examples:\n'
               '  ./cocos2dx.py build-native sdk android [debug|release]\n'
               '  ./cocos2dx.py build-native sdk ios\n'
               '  ./cocos2dx.py build-native test-library android|ios\n'
               '  ./cocos2dx.py build-native test-options android\n'
               '  ./cocos2dx.py run test-app android|ios <path of the Cocos2d-x test project>\n'
               '  ./cocos2dx.py run example-app android|ios <path of the Cocos2d-x example project>\n',
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('action', choices=['build-native', 'run'])
    parser.add_argument('target', choices=['sdk', 'test-library', 'test-options', *APPS])
    parser.add_argument('platform', choices=['android', 'ios'])
    parser.add_argument('extra', nargs='?', help='debug|release for build-native, the app project path for run')
    args = parser.parse_args()

    if args.action == 'build-native':
        if args.target in APPS:
            parser.error('build-native takes sdk, test-library or test-options')
        if args.target == 'test-options' and args.platform == 'ios':
            parser.error('test-options exists on android only')
        mode = args.extra or 'release'
        if mode not in ['debug', 'release']:
            parser.error('build mode is debug or release')
        if args.platform == 'android':
            build_android(args.target, mode)
        else:
            build_ios(args.target)
        return

    if args.target not in APPS or not args.extra:
        parser.error('run takes example-app or test-app, a platform and the app project path')
    app = os.path.abspath(os.path.expanduser(args.extra))
    if not os.path.isdir(f'{app}/Classes'):
        parser.error(f'{app} is not a Cocos2d-x project')
    copy_sources(args.target, app)
    if args.platform == 'android':
        run_android(args.target, app)
    else:
        run_ios(args.target, app)


if __name__ == '__main__':
    try:
        main()
    except (subprocess.CalledProcessError, FileNotFoundError) as failure:
        error(f'Failed: {failure}')
        sys.exit(1)
