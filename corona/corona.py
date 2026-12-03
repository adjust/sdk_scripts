#!/usr/bin/env python3
import sys
sys.dont_write_bytecode = True

import argparse, os, shutil, subprocess, tempfile
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from utils import *

set_log_tag('CORONA-SDK')

ROOT = root_dir()
ANDROID_SDK = f'{ROOT}/ext/android/sdk'
IOS_SDK = f'{ROOT}/ext/ios/sdk'
SOLAR2D_NATIVE = os.path.expanduser('~/Library/Application Support/Corona/Native')

# lowest iOS version Xcode 27 still builds for
IOS_DEPLOYMENT_TARGET = '15.0'

# an app keeps its Lua code in <dir>/Corona and its native projects in <dir>/android and <dir>/ios
APPS = {
    'example-app': {
        'dir': f'{ROOT}/plugin',
        'package': {'android': 'com.mycompany.app', 'ios': 'com.adjust.examples'},
    },
    'test-app': {
        'dir': f'{ROOT}/test',
        'package': {'android': 'com.adjust.testapp', 'ios': 'com.adjust.examples'},
    },
}

# built static framework -> directory that gets its library and headers
IOS_LIBS = {
    'sdk': (f'{IOS_SDK}/sdk_distribution/frameworks-static/AdjustSdk-iOS-Static-framework/AdjustSdk.framework',
               f'{ROOT}/plugin/ios/Plugin'),
    'test-library': (f'{IOS_SDK}/sdk_distribution/test-static-framework-device/AdjustTestLibrary.framework',
                     f'{ROOT}/test/ios/Plugin'),
}


def build_android_jar(module, mode):
    require_dir(ANDROID_SDK)
    info(f'Building Android {module} in {mode} mode ...')
    change_dir(f'{ANDROID_SDK}/Adjust')
    run(['./gradlew', 'clean', f':tests:{module}:assemble{mode.capitalize()}'])
    jars = f'{ANDROID_SDK}/Adjust/tests/{module}/build/intermediates/aar_main_jar/{mode}/sync{mode.capitalize()}LibJars'
    copy_file(f'{jars}/classes.jar', f'{ROOT}/test/android/plugin/libs/adjust-{module}.jar')


def build_ios(target, simulator=False):
    require_dir(IOS_SDK)
    framework, out = IOS_LIBS[target]
    name = os.path.basename(framework).replace('.framework', '')

    info(f'Building iOS {name} ...')
    # the native projects are still on iOS 12.0, which Xcode 27 rejects; an xcconfig passed through the
    # environment also reaches the xcodebuild calls that the native build script makes on its own
    with tempfile.NamedTemporaryFile('w', suffix='.xcconfig') as xcconfig:
        xcconfig.write(f'IPHONEOS_DEPLOYMENT_TARGET = {IOS_DEPLOYMENT_TARGET}\n')
        xcconfig.flush()
        env = {**os.environ, 'XCODE_XCCONFIG_FILE': xcconfig.name}
        if target == 'sdk':
            change_dir(IOS_SDK)
            run(['./scripts/build_frameworks.sh', '-fs', '-ios'], env=env)
            if simulator:
                # the native script builds its simulator slice for Intel only
                run(['xcodebuild', '-project', 'Adjust.xcodeproj', '-target', 'AdjustSdkStatic', '-configuration', 'Release',
                     '-sdk', 'iphonesimulator', '-arch', 'arm64', '-arch', 'x86_64', 'build'], env=env)
        else:
            change_dir(f'{IOS_SDK}/AdjustTests/AdjustTestLibrary')
            run(['xcodebuild', '-project', 'AdjustTestLibrary.xcodeproj', '-target', 'AdjustTestLibraryStatic',
                 '-configuration', 'Debug', 'clean', 'build'], env=env)

    if not os.path.isdir(framework):
        error(f'{framework} was not produced by the build.')
        sys.exit(1)

    # a Solar2D plugin links a plain static library and reads the headers from its own directory
    copy_file(os.path.realpath(f'{framework}/{name}'), f'{out}/{name}.a')
    copy_dir(os.path.realpath(f'{framework}/Headers'), out)


def build_test_library(platform, mode):
    if platform == 'android':
        build_android_jar('test-library', mode)
    else:
        build_ios('test-library')


def build_wrapper(platform, simulator=False):
    if platform == 'android':
        info('Building the Android plugin ...')
        change_dir(f'{ROOT}/plugin/android')
        run(['./gradlew', 'plugin:clean', 'plugin:assemble'])
        jar = f'{ROOT}/plugin/android/plugin/build/intermediates/aar_main_jar/release/syncReleaseLibJars/classes.jar'
        for out in ['dist/android', 'plugin/android/app/libs', 'test/android/app/libs']:
            copy_file(jar, f'{ROOT}/{out}/plugin.adjust.jar')
        return

    build_ios('sdk', simulator)
    info('Building the iOS plugin ...')
    change_dir(f'{ROOT}/plugin/ios')
    run(['xcodebuild', '-project', 'Plugin.xcodeproj', '-target', 'plugin_adjust', '-configuration', 'Release', 'clean', 'build'])
    for out in ['dist/iphone', 'plugin/ios', 'test/ios']:
        copy_file(f'{ROOT}/plugin/ios/build/Release-iphoneos/libplugin_adjust.a', f'{ROOT}/{out}/libplugin_adjust.a')
    if simulator:
        # the plugin carries the native SDK inside, so the simulator build swaps in the native simulator library
        native = f'{IOS_SDK}/sdk_distribution/AdjustSdkStatic/iphonesimulator/AdjustSdk.framework/Versions/A/AdjustSdk'
        run(['xcodebuild', '-project', 'Plugin.xcodeproj', '-target', 'plugin_adjust', '-configuration', 'Release',
             '-sdk', 'iphonesimulator', '-arch', 'arm64', '-arch', 'x86_64',
             'EXCLUDED_SOURCE_FILE_NAMES=AdjustSdk.a', f'OTHER_LIBTOOLFLAGS={native}', 'clean', 'build'])
        copy_file(f'{ROOT}/plugin/ios/build/Release-iphonesimulator/libplugin_adjust.a', f'{ROOT}/dist/iphone-sim/libplugin_adjust.a')


def build_test_plugin(platform):
    info(f'Building the {platform} test plugin ...')
    change_dir(f'{ROOT}/test/{platform}')
    if platform == 'android':
        run(['./gradlew', 'plugin:clean', 'plugin:assemble'])
        jar = f'{ROOT}/test/android/plugin/build/intermediates/aar_main_jar/release/syncReleaseLibJars/classes.jar'
        copy_file(jar, f'{ROOT}/test/android/app/libs/test.adjust.jar')
    else:
        run(['xcodebuild', '-project', 'Plugin.xcodeproj', '-target', 'plugin_library', '-configuration', 'Release', 'clean', 'build'])
        copy_file(f'{ROOT}/test/ios/build/Release-iphoneos/libplugin_library.a', f'{ROOT}/test/ios/libplugin_library.a')


def check_setup(platform=None):
    tools = [('xcodebuild', 'install Xcode')]
    if platform == 'android':
        tools = [('adb', 'install Android SDK platform-tools and add them to PATH')]
    problems = [f'{tool} not found in PATH. Fix: {fix}' for tool, fix in tools if shutil.which(tool) is None]
    if not os.path.isdir(SOLAR2D_NATIVE):
        problems.append(f'{SOLAR2D_NATIVE} not found. Fix: install Solar2D and run its "Setup Corona Native" app')

    if problems:
        error('Setup is incomplete. Fix the following and re-run:')
        for problem in problems:
            error(f'  - {problem}')
        sys.exit(1)


def run_app(target, platform):
    app = APPS[target]
    change_dir(f'{app["dir"]}/{platform}')

    if platform == 'android':
        run(['adb', 'uninstall', app['package']['android']], allow_failure=True)
        info('Building and running the app ...')
        run(['./gradlew', ':app:assembleDebug'])
        run(['adb', 'install', '-r', 'app/build/outputs/apk/debug/app-debug.apk'])
        run(['adb', 'shell', 'monkey', '-p', app['package']['android'], '1'])
        return

    team = apple_development_team()
    if not team:
        error('No Apple Development certificate found. Fix: sign in to Xcode with your Apple ID')
        sys.exit(1)
    info('Building the app ...')
    # Solar2D finds the plugins by symbol name at runtime and a release build strips those symbols
    run(['xcodebuild', '-project', 'App.xcodeproj', '-scheme', 'App', '-configuration', 'Debug',
         '-destination', 'generic/platform=iOS', '-derivedDataPath', 'build',
         f'DEVELOPMENT_TEAM={team}', 'CODE_SIGN_STYLE=Automatic', 'build'])

    udid = connected_ios_device()
    if not udid:
        error('No connected iOS device found.')
        sys.exit(1)
    info(f'Installing and launching on {udid} ...')
    run(['xcrun', 'devicectl', 'device', 'install', 'app', '--device', udid, 'build/Build/Products/Debug-iphoneos/App.app'])
    run(['xcrun', 'devicectl', 'device', 'process', 'launch', '--terminate-existing', '--device', udid, app['package']['ios']])


def main():
    parser = argparse.ArgumentParser(
        description='Build and run the Adjust Corona SDK apps.',
        epilog='examples:\n'
               '  ./corona.py build-native test-library android [debug|release]\n'
               '  ./corona.py build-native test-library ios\n'
               '  ./corona.py build-native test-options android [debug|release]\n'
               '  ./corona.py build-wrapper\n'
               '  ./corona.py run example-app android\n'
               '  ./corona.py run test-app ios\n',
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('action', choices=['build-native', 'build-wrapper', 'run'])
    parser.add_argument('target', nargs='?', choices=['test-library', 'test-options', *APPS])
    parser.add_argument('platform', nargs='?', choices=['android', 'ios'])
    parser.add_argument('mode', nargs='?', default='debug', choices=['debug', 'release'])
    args = parser.parse_args()

    if args.action == 'build-wrapper':
        if args.target or args.platform:
            parser.error('build-wrapper takes no target or platform')
        check_setup()
        build_wrapper('android')
        build_wrapper('ios', simulator=True)
        return

    if not args.target or not args.platform:
        parser.error(f'{args.action} needs a target and a platform')
    if args.action == 'build-native' and args.target not in ['test-library', 'test-options']:
        parser.error('build-native takes test-library or test-options')
    if args.action == 'run' and args.target not in APPS:
        parser.error('run takes example-app or test-app')
    if args.target == 'test-options' and args.platform == 'ios':
        parser.error('test-options exists on android only')

    if args.action == 'build-native':
        if args.target == 'test-library':
            build_test_library(args.platform, args.mode)
        else:
            build_android_jar('test-options', args.mode)
        return

    check_setup(args.platform)
    build_wrapper(args.platform)
    if args.target == 'test-app':
        build_test_library(args.platform, args.mode)
        if args.platform == 'android':
            build_android_jar('test-options', args.mode)
        build_test_plugin(args.platform)
    run_app(args.target, args.platform)


if __name__ == '__main__':
    try:
        main()
    except (subprocess.CalledProcessError, FileNotFoundError) as failure:
        error(f'Failed: {failure}')
        sys.exit(1)
