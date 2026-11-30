#!/usr/bin/env python3
import sys
sys.dont_write_bytecode = True

import argparse, os, shutil, subprocess, tempfile
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from utils import *

set_log_tag('FLUTTER-SDK')

ROOT = root_dir()
ANDROID_SDK = f'{ROOT}/ext/android/sdk'
IOS_SDK = f'{ROOT}/ext/ios/sdk'

# lowest iOS version Xcode 27 still builds for
IOS_DEPLOYMENT_TARGET = '15.0'

APPS = {
    'example-app': {
        'dir': f'{ROOT}/example',
        'package': 'com.adjust.examples',
    },
    'test-app': {
        'dir': f'{ROOT}/test/app',
        'package': 'com.adjust.examples',
    },
}


def build_android_jar(module, mode):
    require_dir(ANDROID_SDK)
    info(f'Building Android {module} in {mode} mode ...')
    change_dir(f'{ANDROID_SDK}/Adjust')
    run(['./gradlew', 'clean', f':tests:{module}:assemble{mode.capitalize()}'])
    jars = f'{ANDROID_SDK}/Adjust/tests/{module}/build/intermediates/aar_main_jar/{mode}/sync{mode.capitalize()}LibJars'
    copy_file(f'{jars}/classes.jar', f'{ROOT}/test/android/libs/adjust-{module}.jar')


def build_test_library(platform, mode):
    if platform == 'android':
        build_android_jar('test-library', mode)
        return

    require_dir(IOS_SDK)
    # the static target builds both slices itself and dittos the result into sdk_distribution
    built = f'{IOS_SDK}/sdk_distribution/test-static-framework-device/AdjustTestLibrary.framework'
    out = f'{ROOT}/test/ios/AdjustTestLibrary.framework'

    info('Building iOS test library framework ...')
    change_dir(f'{IOS_SDK}/AdjustTests/AdjustTestLibrary')
    # the project is still on iOS 12.0, which Xcode 27 rejects; the static target builds its second slice
    # with a nested xcodebuild that ignores our command line, so pass the override through the environment
    with tempfile.NamedTemporaryFile('w', suffix='.xcconfig') as xcconfig:
        xcconfig.write(f'IPHONEOS_DEPLOYMENT_TARGET = {IOS_DEPLOYMENT_TARGET}\n')
        xcconfig.flush()
        run(['xcodebuild', '-project', 'AdjustTestLibrary.xcodeproj', '-target', 'AdjustTestLibraryStatic',
             '-configuration', 'Debug', 'clean', 'build'], env={**os.environ, 'XCODE_XCCONFIG_FILE': xcconfig.name})

    if not os.path.isdir(built):
        error(f'{built} was not produced by the build.')
        sys.exit(1)

    remove_dir(out)
    copy_dir(built, out)


def check_setup(platform):
    tools = [('flutter', 'install Flutter: https://docs.flutter.dev/get-started/install')]
    if platform == 'android':
        tools.append(('adb', 'install Android SDK platform-tools and add them to PATH'))
    else:
        tools.append(('pod', 'sudo gem install cocoapods'))
    problems = [f'{tool} not found in PATH. Fix: {fix}' for tool, fix in tools if shutil.which(tool) is None]

    if problems:
        error('Setup is incomplete. Fix the following and re-run:')
        for problem in problems:
            error(f'  - {problem}')
        sys.exit(1)


def run_app(target, platform, simulator=False):
    app = APPS[target]
    change_dir(app['dir'])

    if platform == 'android':
        run(['adb', 'uninstall', app['package']], allow_failure=True)
        info('Building and running the app ...')
        run(['flutter', 'build', 'apk', '--debug'])
        run(['adb', 'install', '-r', 'build/app/outputs/flutter-apk/app-debug.apk'])
        run(['adb', 'shell', 'monkey', '-p', app['package'], '1'])
    elif simulator:
        info('Building and running the app ...')
        run(['flutter', 'build', 'ios', '--simulator', '--debug'])
        run(['xcrun', 'simctl', 'install', 'booted', 'build/ios/iphonesimulator/Runner.app'])
        run(['xcrun', 'simctl', 'launch', 'booted', app['package']])
    else:
        # a debug build only starts on a device under the flutter tool, so build release and install ourselves
        info('Building the app ...')
        run(['flutter', 'build', 'ios', '--release'])
        udid = connected_ios_device()
        if not udid:
            error('No connected iOS device found.')
            sys.exit(1)
        info(f'Installing and launching on {udid} ...')
        run(['xcrun', 'devicectl', 'device', 'install', 'app', '--device', udid, 'build/ios/iphoneos/Runner.app'])
        run(['xcrun', 'devicectl', 'device', 'process', 'launch', '--terminate-existing', '--device', udid, app['package']])


def main():
    parser = argparse.ArgumentParser(
        description='Build and run the Adjust Flutter SDK apps.',
        epilog='examples:\n'
               '  ./flutter.py build-native test-library android [debug|release]\n'
               '  ./flutter.py build-native test-library ios\n'
               '  ./flutter.py build-native test-options android [debug|release]\n'
               '  ./flutter.py run example-app android\n'
               '  ./flutter.py run test-app ios\n'
               '  ./flutter.py run example-app ios --simulator\n',
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('action', choices=['build-native', 'run'])
    parser.add_argument('target', choices=['test-library', 'test-options', *APPS])
    parser.add_argument('platform', choices=['android', 'ios'])
    parser.add_argument('mode', nargs='?', default='debug', choices=['debug', 'release'])
    parser.add_argument('--simulator', action='store_true', help='run on a simulator instead of a connected device')
    args = parser.parse_args()

    if args.action == 'build-native' and args.target not in ['test-library', 'test-options']:
        parser.error('build-native takes test-library or test-options')
    if args.action == 'run' and args.target not in APPS:
        parser.error('run takes example-app or test-app')
    if args.target == 'test-options' and args.platform == 'ios':
        parser.error('test-options exists on android only')
    if args.simulator and args.platform == 'android':
        parser.error('--simulator applies to ios only')

    if args.action == 'build-native':
        if args.target == 'test-library':
            build_test_library(args.platform, args.mode)
        else:
            build_android_jar('test-options', args.mode)
        return

    check_setup(args.platform)
    if args.target == 'test-app':
        build_test_library(args.platform, args.mode)
        if args.platform == 'android':
            build_android_jar('test-options', args.mode)
    run_app(args.target, args.platform, args.simulator)


if __name__ == '__main__':
    try:
        main()
    except (subprocess.CalledProcessError, FileNotFoundError) as failure:
        error(f'Failed: {failure}')
        sys.exit(1)
