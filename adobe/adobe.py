#!/usr/bin/python

import os, sys
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from utils import *
import anes as ane
import apps as app
import extensions as extension
import argparse

# set script tag
set_log_tag('ADOBE-AIR-SDK')

# make sure script gets executed and not imported somewhere
if __name__ != "__main__":
    error('Error. Do not import this script, but run it explicitly.')
    exit()

# usage message
usage_message = """List of potential commands that can be executed:
                     adobe build-extension sdk android debug
                     adobe build-extension sdk android release
                     adobe build-extension sdk ios debug
                     adobe build-extension sdk ios release
                     adobe build-extension test android debug
                     adobe build-extension test android release
                     adobe build-extension test ios debug
                     adobe build-extension test ios release
                     adobe build-ane sdk
                     adobe build-ane test
                     adobe build-ane plugins
                     adobe run-app example android
                     adobe run-app example ios
                     adobe run-app test android
                     adobe run-app test ios
                """

args_count = len(sys.argv)

# too few arguments
if args_count < 3 or args_count > 5:
    error('Error. Wrong number of arguments.')
    debug(usage_message)
    exit()

# at this point, valid number of arguments has been passed to the script
# let's check how many of them are there (can be either 4 or 5)

build_object = sys.argv[1].lower()
app_type = sys.argv[2].lower()
if args_count > 3:
    platform = sys.argv[3].lower()
if args_count > 4:
    build_mode = sys.argv[4].lower()

# check argument values
if build_object != 'build-extension' and build_object != 'build-ane' and build_object != 'run-app':
    error('Error. Invalid parameter [build_object] passed: {0}'.format(build_object))
    debug(usage_message)
    exit()
if app_type != 'sdk' and app_type != 'test' and app_type != 'example' and app_type != 'plugins':
    error('Error. Invalid parameter [app_type] passed: {0}'.format(app_type))
    debug(usage_message)
    exit()
if args_count > 3 and platform != 'android' and platform != 'ios':
    error('Error. Invalid parameter [platform] passed: {0}'.format(platform))
    debug(usage_message)
    exit()
if args_count > 4 and build_mode != 'debug' and build_mode != 'release':
    error('Error. Invalid parameter [build_mode] passed: {0}'.format(build_mode))
    debug(usage_message)
    exit()

try:
    # ------------------------------------------------------------------
    # Build extension.
    # ------------------------------------------------------------------
    if args_count == 5 and build_object == 'build-extension':
        if app_type == 'sdk':
            extension.build_extension_sdk(platform, build_mode)
        elif app_type == 'test':
            extension.build_extension_test(platform, build_mode)
    # ------------------------------------------------------------------
    # Build ANE.
    # ------------------------------------------------------------------
    elif args_count == 3 and build_object == 'build-ane':
        if app_type == 'sdk':
            extension.build_extension_sdk_android_release()
            extension.build_extension_sdk_ios_release()
            ane.build_ane_sdk()
        elif app_type == 'test':
            extension.build_extension_test_android_debug()
            extension.build_extension_test_ios_debug()
            ane.build_ane_test()
        elif app_type == 'plugins':
            ane.build_ane_plugins()
    # ------------------------------------------------------------------
    # Run example or test app.
    # ------------------------------------------------------------------
    elif args_count == 4 and build_object == 'run-app':
        if app_type == 'example':
            # extension.build_extension_sdk_android_release()
            # extension.build_extension_sdk_ios_release()
            # ane.build_ane_sdk()
            if platform == 'android':
                extension.build_extension_sdk_android_release()
                ane.build_ane_sdk()
                app.build_and_run_app_example_android()
            elif platform == 'ios':
                extension.build_extension_sdk_ios_release()
                ane.build_ane_sdk()
                app.build_and_run_app_example_ios()
        elif app_type == 'test':
            # extension.build_extension_sdk_android_release()
            # extension.build_extension_sdk_ios_release()
            # extension.build_extension_test_android_debug()
            # extension.build_extension_test_ios_debug()
            # ane.build_ane_sdk()
            # ane.build_ane_test()
            if platform == 'android':
                extension.build_extension_sdk_android_release()
                extension.build_extension_test_android_debug()
                ane.build_ane_sdk()
                ane.build_ane_test()
                app.build_and_run_app_test_android()
            elif platform == 'ios':
                extension.build_extension_sdk_ios_release()
                extension.build_extension_test_ios_debug()
                ane.build_ane_sdk()
                ane.build_ane_test()
                app.build_and_run_app_test_ios()
    else:
        error('Error. Wrong arguments.')
        debug(usage_message)
        exit()
finally:
    # Remove autocreated Python compiled files.
    remove_files_with_pattern('*.pyc', get_scripts_dir())
    debug_green('Script completed!')
