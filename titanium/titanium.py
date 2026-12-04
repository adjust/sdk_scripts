#!/usr/bin/env python3
import sys
sys.dont_write_bytecode = True

import argparse, base64, datetime, glob, json, os, plistlib, subprocess, tempfile, zipfile
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from utils import *

set_log_tag('TITANIUM-SDK')

ROOT = root_dir()
ANDROID_SDK = f'{ROOT}/ext/android/sdk'
IOS_SDK = f'{ROOT}/ext/ios/sdk'
TITANIUM_SDK = '14.0.1.GA'

# lowest iOS version Xcode 27 still builds for
IOS_DEPLOYMENT_TARGET = '15.0'

# Titanium module projects
MODULES = {
    'sdk': {'android': f'{ROOT}/android/android', 'ios': f'{ROOT}/ios/ios'},
    'test': {'android': f'{ROOT}/test/module/android/android', 'ios': f'{ROOT}/test/module/ios/ios'},
}

APPS = {
    'example-app': {'dir': f'{ROOT}/example', 'modules': ['sdk'], 'name': 'AdjustExample'},
    'test-app': {'dir': f'{ROOT}/test/app', 'modules': ['sdk', 'test'], 'name': 'AdjustTest'},
}
APP_PACKAGE = 'com.adjust.examples'


def titanium_env():
    # Titanium 14 builds Android with Java 17 or newer
    env = dict(os.environ)
    try:
        env['JAVA_HOME'] = output(['/usr/libexec/java_home', '-v', '17+'])
    except subprocess.CalledProcessError:
        pass
    return env


def check_setup():
    try:
        node = int(output(['node', '--version']).lstrip('v').split('.')[0])
        output(['ti', '--version'])
    except (subprocess.CalledProcessError, FileNotFoundError, ValueError):
        node = 0
    if node < 22:
        error('Titanium needs Node.js 22 or newer with the titanium and alloy packages. '
              'Fix: nvm use 24 && npm install -g titanium alloy')
        sys.exit(1)
    if TITANIUM_SDK not in output(['ti', 'sdk', 'list', '--no-banner']):
        error(f'Titanium SDK {TITANIUM_SDK} is not installed. Fix: ti sdk install {TITANIUM_SDK}')
        sys.exit(1)


def build_android_jar(module, mode):
    # test-library and test-options of the native SDK, as plain jars for the test module
    require_dir(ANDROID_SDK)
    info(f'Building Android {module} ({mode}) ...')
    change_dir(f'{ANDROID_SDK}/Adjust')
    run(['./gradlew', f':tests:{module}:assemble{mode.capitalize()}'], env=titanium_env())
    copy_file(f'{ANDROID_SDK}/Adjust/tests/{module}/build/intermediates/aar_main_jar/{mode}/sync{mode.capitalize()}LibJars/classes.jar',
              f'{MODULES["test"]["android"]}/lib/adjust-{module}.jar')


def build_ios_test_library():
    require_dir(IOS_SDK)
    info('Building iOS test library ...')
    out = f'{MODULES["test"]["ios"]}/platform/AdjustTestLibrary.xcframework'
    change_dir(f'{IOS_SDK}/AdjustTests/AdjustTestLibrary')
    with tempfile.TemporaryDirectory() as tmp:
        # the native project is still on iOS 12.0, which Xcode 27 rejects
        xcconfig = f'{tmp}/deployment.xcconfig'
        with open(xcconfig, 'w') as f:
            f.write(f'IPHONEOS_DEPLOYMENT_TARGET = {IOS_DEPLOYMENT_TARGET}\n')
        env = {**os.environ, 'XCODE_XCCONFIG_FILE': xcconfig}
        command = ['xcodebuild', '-create-xcframework']
        for sdk in ['iphoneos', 'iphonesimulator']:
            run(['xcodebuild', '-project', 'AdjustTestLibrary.xcodeproj', '-target', 'AdjustTestLibraryStatic',
                 '-configuration', 'Debug', '-sdk', sdk, 'ONLY_ACTIVE_ARCH=NO', f'SYMROOT={tmp}/{sdk}', 'build'], env=env)
            built = f'{tmp}/{sdk}/Debug-{sdk}'
            # the module imports <AdjustTestLibrary/...>, so the headers go one folder deeper
            copy_dir(f'{built}/Static/AdjustTestLibrary.framework/Headers', f'{tmp}/headers-{sdk}/AdjustTestLibrary')
            command += ['-library', f'{built}/libAdjustTestLibrary.a', '-headers', f'{tmp}/headers-{sdk}']
        remove_dir(out)
        run(command + ['-output', out])


def build_module(module, platform):
    if platform == 'ios':
        # the iOS module compiles against the public headers of the native SDK in ext/ios/sdk
        require_dir(IOS_SDK)
    project = MODULES[module][platform]
    info(f'Building {module} module for {platform} ...')
    change_dir(project)
    run(['ti', 'build', '-p', platform, '--build-only', '--sdk', TITANIUM_SDK, '--no-prompt', '--no-banner'], env=titanium_env())
    return sorted(glob.glob(f'{project}/dist/*.zip'), key=os.path.getmtime)[-1]


def install_modules(app_dir, platform, zips):
    # modules in <app>/modules win over the ones installed into Titanium
    remove_dir(f'{app_dir}/modules/{"iphone" if platform == "ios" else platform}')
    for path in zips:
        info(f'Installing {os.path.basename(path)} into {app_dir}/modules ...')
        with zipfile.ZipFile(path) as archive:
            archive.extractall(app_dir)


def hardware_udid(device):
    # devicectl names the phone by its CoreDevice identifier, profiles list its hardware UDID
    with tempfile.TemporaryDirectory() as tmp:
        path = f'{tmp}/device.json'
        subprocess.check_call(['xcrun', 'devicectl', 'device', 'info', 'details', '--device', device,
                               '--quiet', '--json-output', path], stdout=subprocess.DEVNULL)
        with open(path) as f:
            return json.load(f)['result']['hardwareProperties']['udid']


def ios_signing(device):
    # Apple Development certificate and a development profile for the apps which Titanium accepts:
    # valid, not managed by Xcode, made for this certificate and this device
    udid = hardware_udid(device)
    identities = output(['security', 'find-identity', '-v', '-p', 'codesigning'])
    names = [line.split('"')[1] for line in identities.splitlines() if '"Apple Development:' in line]
    team = apple_development_team()
    if not names or not team:
        error('No Apple Development certificate found. Fix: sign in to Xcode with your Apple ID')
        sys.exit(1)
    pem = output(['security', 'find-certificate', '-c', names[0], '-p'])
    certificate = base64.b64decode(''.join(line for line in pem.splitlines() if not line.startswith('-----')))
    candidates = []
    for folder in ['~/Library/MobileDevice/Provisioning Profiles', '~/Library/Developer/Xcode/UserData/Provisioning Profiles']:
        for path in glob.glob(os.path.join(os.path.expanduser(folder), '*.mobileprovision')):
            profile = plistlib.loads(subprocess.check_output(['security', 'cms', '-D', '-i', path], stderr=subprocess.DEVNULL))
            app_id = profile.get('Entitlements', {}).get('application-identifier', '')
            if profile['ExpirationDate'] < datetime.datetime.now() or profile.get('IsXcodeManaged') \
                    or certificate not in profile.get('DeveloperCertificates', []) \
                    or udid not in profile.get('ProvisionedDevices', []):
                continue
            if app_id == f'{team}.{APP_PACKAGE}':
                candidates.insert(0, profile['UUID'])
            elif app_id == f'{team}.*':
                candidates.append(profile['UUID'])
    if not candidates:
        error(f'No valid development profile for {APP_PACKAGE} which includes device {udid}.')
        sys.exit(1)
    return names[0], candidates[0]


def run_app(target, platform):
    app = APPS[target]
    zips = [build_module(module, platform) for module in app['modules']]
    install_modules(app['dir'], platform, zips)
    for path in glob.glob(f'{ROOT}/js/*.js'):
        copy_file(path, f'{app["dir"]}/app/lib/{os.path.basename(path)}')
    change_dir(app['dir'])

    if platform == 'android':
        info('Building and running the app ...')
        run(['ti', 'build', '-p', 'android', '-T', 'device', '--build-only', '--sdk', TITANIUM_SDK,
             '--no-prompt', '--no-banner'], env=titanium_env())
        run(['adb', 'uninstall', APP_PACKAGE], allow_failure=True)
        run(['adb', 'install', '-r', 'build/android/app/build/outputs/apk/debug/app-debug.apk'])
        run(['adb', 'shell', 'monkey', '-p', APP_PACKAGE, '1'])
        return

    device = connected_ios_device()
    if not device:
        error('No connected iOS device found.')
        sys.exit(1)
    certificate, profile = ios_signing(device)
    info('Building the app ...')
    run(['ti', 'build', '-p', 'ios', '-T', 'device', '--build-only', '--sdk', TITANIUM_SDK,
         '-V', certificate, '-P', profile, '--no-prompt', '--no-banner'])
    info(f'Installing and launching on {device} ...')
    run(['xcrun', 'devicectl', 'device', 'install', 'app', '--device', device,
         f'build/iphone/build/Products/Debug-iphoneos/{app["name"]}.app'])
    run(['xcrun', 'devicectl', 'device', 'process', 'launch', '--terminate-existing', '--device', device, APP_PACKAGE])


def main():
    parser = argparse.ArgumentParser(
        description='Build and run the Adjust Titanium SDK modules and apps.',
        epilog='examples:\n'
               '  ./titanium.py build-native test-library android [debug|release]\n'
               '  ./titanium.py build-native test-library ios\n'
               '  ./titanium.py build-native test-options android [debug|release]\n'
               '  ./titanium.py build-wrapper [android|ios]\n'
               '  ./titanium.py run example-app android\n'
               '  ./titanium.py run test-app ios\n',
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('action', choices=['build-native', 'build-wrapper', 'run'])
    parser.add_argument('target', nargs='?', choices=['test-library', 'test-options', 'android', 'ios', *APPS])
    parser.add_argument('platform', nargs='?', choices=['android', 'ios'])
    parser.add_argument('mode', nargs='?', default='debug', choices=['debug', 'release'])
    args = parser.parse_args()

    if args.action == 'build-wrapper':
        if args.target not in [None, 'android', 'ios'] or args.platform:
            parser.error('build-wrapper takes an optional platform only')
        check_setup()
        for platform in [args.target] if args.target else ['android', 'ios']:
            build_module('sdk', platform)
        return

    if args.target in ['android', 'ios'] or not args.target or not args.platform:
        parser.error(f'{args.action} needs a target and a platform')
    if args.action == 'build-native' and args.target not in ['test-library', 'test-options']:
        parser.error('build-native takes test-library or test-options')
    if args.action == 'run' and args.target not in APPS:
        parser.error('run takes example-app or test-app')
    if args.target == 'test-options' and args.platform == 'ios':
        parser.error('test-options exists on android only')

    if args.action == 'build-native':
        if args.target == 'test-options' or args.platform == 'android':
            build_android_jar(args.target, args.mode)
        else:
            build_ios_test_library()
        return

    check_setup()
    if args.target == 'test-app':
        if args.platform == 'android':
            build_android_jar('test-library', args.mode)
            build_android_jar('test-options', args.mode)
        else:
            build_ios_test_library()
    run_app(args.target, args.platform)


if __name__ == '__main__':
    try:
        main()
    except (subprocess.CalledProcessError, FileNotFoundError) as failure:
        error(f'Failed: {failure}')
        sys.exit(1)
