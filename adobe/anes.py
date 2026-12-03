import os, re
from utils import *

dir_root = get_root_dir()
version = get_version_string()

# Build Adobe AIR SDK ANE.
def build_ane_sdk():
    dir_build       = '{0}/build'.format(dir_root)
    dir_src         = '{0}/src'.format(dir_root)
    dir_ext_android = '{0}/ext/android'.format(dir_root)
    dir_ext_ios     = '{0}/ext/ios'.format(dir_root)

    # Check for presence of submodule directories.
    debug_green('Checking for presence of submodules directories ...')
    check_submodule_dir('iOS', dir_ext_ios + '/sdk')
    check_submodule_dir('Android', dir_ext_android + '/sdk')

    # Go to root directory.
    debug_green('Moving to root directory ...')
    change_dir(dir_root)

    # Recreate 'build' directory and it's 'default' sub-directory.
    debug_green('Recreating \'build\' and \'build/default\' directories ...')
    recreate_dir(dir_build)
    recreate_dir('{0}/default'.format(dir_build))

    # Run 'compc' command.
    debug_green('Running compc ...')
    adobe_air_compc_sdk(dir_root, dir_build)

    # Remove 'catalog.xml' file.
    remove_file_if_exists('{0}/default/catalog.xml'.format(dir_build))

    # Recreate build directories.
    recreate_dir('{0}/Android'.format(dir_build))
    recreate_dir('{0}/Android/libs'.format(dir_build))
    recreate_dir('{0}/Android/libs/armeabi-v7a'.format(dir_build))
    recreate_dir('{0}/Android/libs/arm64-v8a'.format(dir_build))
    recreate_dir('{0}/Android/libs/x86'.format(dir_build))
    recreate_dir('{0}/Android/libs/x86_64'.format(dir_build))

    recreate_dir('{0}/Android64'.format(dir_build))
    recreate_dir('{0}/Android64/libs'.format(dir_build))
    recreate_dir('{0}/Android64/libs/armeabi-v7a'.format(dir_build))
    recreate_dir('{0}/Android64/libs/arm64-v8a'.format(dir_build))
    recreate_dir('{0}/Android64/libs/x86'.format(dir_build))
    recreate_dir('{0}/Android64/libs/x86_64'.format(dir_build))

    recreate_dir('{0}/Android-x86'.format(dir_build))
    recreate_dir('{0}/Android-x86/libs'.format(dir_build))
    recreate_dir('{0}/Android-x86/libs/armeabi-v7a'.format(dir_build))
    recreate_dir('{0}/Android-x86/libs/arm64-v8a'.format(dir_build))
    recreate_dir('{0}/Android-x86/libs/x86'.format(dir_build))
    recreate_dir('{0}/Android-x86/libs/x86_64'.format(dir_build))

    recreate_dir('{0}/iOS'.format(dir_build))
    recreate_dir('{0}/iOS-x86'.format(dir_build))

    # Copy generated files into build directories.
    # copy_file('{0}/adjust-android.aar'.format(dir_ext_android), '{0}/Android/adjust-android.aar'.format(dir_build))
    # copy_file('{0}/adjust-android.aar'.format(dir_ext_android), '{0}/Android64/adjust-android.aar'.format(dir_build))
    # copy_file('{0}/adjust-android.aar'.format(dir_ext_android), '{0}/Android-x86/adjust-android.aar'.format(dir_build))
    copy_file('{0}/adjust-android.jar'.format(dir_ext_android), '{0}/Android/adjust-android.jar'.format(dir_build))
    copy_file('{0}/adjust-android.jar'.format(dir_ext_android), '{0}/Android64/adjust-android.jar'.format(dir_build))
    copy_file('{0}/adjust-android.jar'.format(dir_ext_android), '{0}/Android-x86/adjust-android.jar'.format(dir_build))
    # copy_file('{0}/adjust-android-signature.aar'.format(dir_ext_android), '{0}/Android/adjust-android-signature.aar'.format(dir_build))
    # copy_file('{0}/adjust-android-signature.aar'.format(dir_ext_android), '{0}/Android64/adjust-android-signature.aar'.format(dir_build))
    # copy_file('{0}/adjust-android-signature.aar'.format(dir_ext_android), '{0}/Android-x86/adjust-android-signature.aar'.format(dir_build))
    copy_file('{0}/adjust-android-signature/classes.jar'.format(dir_ext_android), '{0}/Android/adjust-android-signature.jar'.format(dir_build))
    copy_file('{0}/adjust-android-signature/classes.jar'.format(dir_ext_android), '{0}/Android64/adjust-android-signature.jar'.format(dir_build))
    copy_file('{0}/adjust-android-signature/classes.jar'.format(dir_ext_android), '{0}/Android-X86/adjust-android-signature.jar'.format(dir_build))
    copy_file('{0}/adjust-android-signature/jni/armeabi-v7a/libsigner.so'.format(dir_ext_android), '{0}/Android/libs/armeabi-v7a/libsigner.so'.format(dir_build))
    copy_file('{0}/adjust-android-signature/jni/arm64-v8a/libsigner.so'.format(dir_ext_android), '{0}/Android/libs/arm64-v8a/libsigner.so'.format(dir_build))
    copy_file('{0}/adjust-android-signature/jni/x86/libsigner.so'.format(dir_ext_android), '{0}/Android/libs/x86/libsigner.so'.format(dir_build))
    copy_file('{0}/adjust-android-signature/jni/x86_64/libsigner.so'.format(dir_ext_android), '{0}/Android/libs/x86_64/libsigner.so'.format(dir_build))
    copy_file('{0}/adjust-android-signature/jni/armeabi-v7a/libsigner.so'.format(dir_ext_android), '{0}/Android64/libs/armeabi-v7a/libsigner.so'.format(dir_build))
    copy_file('{0}/adjust-android-signature/jni/arm64-v8a/libsigner.so'.format(dir_ext_android), '{0}/Android64/libs/arm64-v8a/libsigner.so'.format(dir_build))
    copy_file('{0}/adjust-android-signature/jni/x86/libsigner.so'.format(dir_ext_android), '{0}/Android64/libs/x86/libsigner.so'.format(dir_build))
    copy_file('{0}/adjust-android-signature/jni/x86_64/libsigner.so'.format(dir_ext_android), '{0}/Android64/libs/x86_64/libsigner.so'.format(dir_build))
    copy_file('{0}/adjust-android-signature/jni/armeabi-v7a/libsigner.so'.format(dir_ext_android), '{0}/Android-x86/libs/armeabi-v7a/libsigner.so'.format(dir_build))
    copy_file('{0}/adjust-android-signature/jni/arm64-v8a/libsigner.so'.format(dir_ext_android), '{0}/Android-x86/libs/arm64-v8a/libsigner.so'.format(dir_build))
    copy_file('{0}/adjust-android-signature/jni/x86/libsigner.so'.format(dir_ext_android), '{0}/Android-x86/libs/x86/libsigner.so'.format(dir_build))
    copy_file('{0}/adjust-android-signature/jni/x86_64/libsigner.so'.format(dir_ext_android), '{0}/Android-x86/libs/x86_64/libsigner.so'.format(dir_build))
    copy_file('{0}/libAdjustExtension.a'.format(dir_ext_ios), '{0}/iOS/libAdjustExtension.a'.format(dir_build))
    copy_dir_content('{0}/AdjustSdk.framework'.format(dir_ext_ios), '{0}/iOS/AdjustSdk.framework'.format(dir_build))
    # copy_dir_content('{0}/AdjustSigSdk.framework'.format(dir_ext_ios), '{0}/iOS/AdjustSigSdk.framework'.format(dir_build))
    copy_file('{0}/AdjustSigSdk.a'.format(dir_ext_ios), '{0}/iOS/AdjustSigSdk.a'.format(dir_build))
    copy_file('{0}/libAdjustExtension.a'.format(dir_ext_ios), '{0}/iOS-x86/libAdjustExtension.a'.format(dir_build))
    copy_dir_content('{0}/AdjustSdk.framework'.format(dir_ext_ios), '{0}/iOS-x86/AdjustSdk.framework'.format(dir_build))
    # copy_dir_content('{0}/AdjustSigSdk.framework'.format(dir_ext_ios), '{0}/iOS-x86/AdjustSigSdk.framework'.format(dir_build))
    copy_file('{0}/AdjustSigSdk.a'.format(dir_ext_ios), '{0}/iOS-x86/AdjustSigSdk.a'.format(dir_build))

    # Generate .swc file.
    debug_green('Making SWC file ...')
    adobe_air_compc_swc_sdk(dir_root, dir_build)

    # Generate SDK ANE file.
    debug_green('Running ADT and finalizing the ANE file generation ...')
    adobe_air_unzip('{0}/Android'.format(dir_build), '{0}/Adjust.swc'.format(dir_build))
    adobe_air_unzip('{0}/Android64'.format(dir_build), '{0}/Adjust.swc'.format(dir_build))
    adobe_air_unzip('{0}/Android-x86'.format(dir_build), '{0}/Adjust.swc'.format(dir_build))
    adobe_air_unzip('{0}/iOS'.format(dir_build), '{0}/Adjust.swc'.format(dir_build))
    adobe_air_unzip('{0}/iOS-x86'.format(dir_build), '{0}/Adjust.swc'.format(dir_build))
    copy_file('{0}/platformoptions_android.xml'.format(dir_src), '{0}/Android/platformoptions_android.xml'.format(dir_build))
    copy_file('{0}/platformoptions_android.xml'.format(dir_src), '{0}/Android64/platformoptions_android.xml'.format(dir_build))
    copy_file('{0}/platformoptions_android.xml'.format(dir_src), '{0}/Android-x86/platformoptions_android.xml'.format(dir_build))
    copy_file('{0}/platformoptions_ios.xml'.format(dir_src), '{0}/iOS/platformoptions_ios.xml'.format(dir_build))
    copy_file('{0}/platformoptions_ios.xml'.format(dir_src), '{0}/iOS-x86/platformoptions_ios.xml'.format(dir_build))
    copy_file('{0}/extension.xml'.format(dir_src), '{0}/extension.xml'.format(dir_build))
    change_dir(dir_build)
    adobe_air_adt_sdk(version)

# Build Adobe AIR SDK test library ANE.
def build_ane_test():
    dir_plugin          = '{0}/test/plugin'.format(dir_root)
    dir_plugin_android  = '{0}/android'.format(dir_plugin)
    dir_plugin_ios      = '{0}/ios'.format(dir_plugin)
    dir_plugin_src      = '{0}/src'.format(dir_plugin)
    dir_plugin_build    = '{0}/build'.format(dir_plugin)

    # Go to root directory.
    debug_green('Moving to root directory ...')
    change_dir(dir_plugin)

    # Recreate 'build' directory and it's 'default' sub-directory.
    debug_green('Recreating \'build\' and \'build/default\' directories ...')
    recreate_dir(dir_plugin_build)
    recreate_dir('{0}/default'.format(dir_plugin_build))

    # Run 'compc' command.
    debug_green('Running compc ...')
    adobe_air_compc_test(dir_plugin, dir_plugin_build)

    # Remove 'catalog.xml' file.
    remove_file_if_exists('{0}/default/catalog.xml'.format(dir_plugin_build))

    # Recreate build directories.
    recreate_dir('{0}/Android'.format(dir_plugin_build))
    recreate_dir('{0}/Android64'.format(dir_plugin_build))
    recreate_dir('{0}/iOS'.format(dir_plugin_build))
    recreate_dir('{0}/Android-x86'.format(dir_plugin_build))
    recreate_dir('{0}/iOS-x86'.format(dir_plugin_build))

    # Copy generated files into build directories.
    copy_file('{0}/adjust-android-test.jar'.format(dir_plugin_android), '{0}/Android/adjust-android-test.jar'.format(dir_plugin_build))
    copy_file('{0}/adjust-android-test-options.jar'.format(dir_plugin_android), '{0}/Android/adjust-android-test-options.jar'.format(dir_plugin_build))
    copy_file('{0}/src/AdjustTestExtension/extension/libs/gson-2.8.6.jar'.format(dir_plugin_android), '{0}/Android/gson-2.8.6.jar'.format(dir_plugin_build))
    copy_file('{0}/src/AdjustTestExtension/extension/libs/Java-WebSocket-1.4.0.jar'.format(dir_plugin_android), '{0}/Android/Java-WebSocket-1.4.0.jar'.format(dir_plugin_build))
    copy_file('{0}/src/AdjustTestExtension/extension/libs/slf4j-simple-1.7.36.jar'.format(dir_plugin_android), '{0}/Android/slf4j-simple-1.7.36.jar'.format(dir_plugin_build))
    copy_file('{0}/src/AdjustTestExtension/extension/libs/slf4j-api-1.7.36.jar'.format(dir_plugin_android), '{0}/Android/slf4j-api-1.7.36.jar'.format(dir_plugin_build))
    copy_file('{0}/adjust-android-test.jar'.format(dir_plugin_android), '{0}/Android64/adjust-android-test.jar'.format(dir_plugin_build))
    copy_file('{0}/adjust-android-test-options.jar'.format(dir_plugin_android), '{0}/Android64/adjust-android-test-options.jar'.format(dir_plugin_build))
    copy_file('{0}/src/AdjustTestExtension/extension/libs/gson-2.8.6.jar'.format(dir_plugin_android), '{0}/Android64/gson-2.8.6.jar'.format(dir_plugin_build))
    copy_file('{0}/src/AdjustTestExtension/extension/libs/Java-WebSocket-1.4.0.jar'.format(dir_plugin_android), '{0}/Android64/Java-WebSocket-1.4.0.jar'.format(dir_plugin_build))
    copy_file('{0}/src/AdjustTestExtension/extension/libs/slf4j-simple-1.7.36.jar'.format(dir_plugin_android), '{0}/Android64/slf4j-simple-1.7.36.jar'.format(dir_plugin_build))
    copy_file('{0}/src/AdjustTestExtension/extension/libs/slf4j-api-1.7.36.jar'.format(dir_plugin_android), '{0}/Android64/slf4j-api-1.7.36.jar'.format(dir_plugin_build))
    copy_file('{0}/libAdjustTestExtension.a'.format(dir_plugin_ios), '{0}/iOS/libAdjustTestExtension.a'.format(dir_plugin_build))
    copy_dir_content('{0}/AdjustTestLibrary.framework'.format(dir_plugin_ios), '{0}/iOS/AdjustTestLibrary.framework'.format(dir_plugin_build))
    copy_file('{0}/adjust-android-test.jar'.format(dir_plugin_android), '{0}/Android-x86/adjust-android-test.jar'.format(dir_plugin_build))
    copy_file('{0}/adjust-android-test-options.jar'.format(dir_plugin_android), '{0}/Android-x86/adjust-android-test-options.jar'.format(dir_plugin_build))
    copy_file('{0}/src/AdjustTestExtension/extension/libs/gson-2.8.6.jar'.format(dir_plugin_android), '{0}/Android-x86/gson-2.8.6.jar'.format(dir_plugin_build))
    copy_file('{0}/src/AdjustTestExtension/extension/libs/Java-WebSocket-1.4.0.jar'.format(dir_plugin_android), '{0}/Android-x86/Java-WebSocket-1.4.0.jar'.format(dir_plugin_build))
    copy_file('{0}/src/AdjustTestExtension/extension/libs/slf4j-simple-1.7.36.jar'.format(dir_plugin_android), '{0}/Android-x86/slf4j-simple-1.7.36.jar'.format(dir_plugin_build))
    copy_file('{0}/src/AdjustTestExtension/extension/libs/slf4j-api-1.7.36.jar'.format(dir_plugin_android), '{0}/Android-x86/slf4j-api-1.7.36.jar'.format(dir_plugin_build))
    copy_file('{0}/libAdjustTestExtension.a'.format(dir_plugin_ios), '{0}/iOS-x86/libAdjustTestExtension.a'.format(dir_plugin_build))
    copy_dir_content('{0}/AdjustTestLibrary.framework'.format(dir_plugin_ios), '{0}/iOS-x86/AdjustTestLibrary.framework'.format(dir_plugin_build))

    # Generate .swc file.
    debug_green('Making SWC file ...')
    adobe_air_compc_swc_test(dir_plugin, dir_plugin_build)

    # Generate SDK test ANE file.
    debug_green('Running ADT and finalizing the ANE file generation ...')
    adobe_air_unzip('{0}/Android'.format(dir_plugin_build), '{0}/AdjustTest.swc'.format(dir_plugin_build))
    adobe_air_unzip('{0}/Android64'.format(dir_plugin_build), '{0}/AdjustTest.swc'.format(dir_plugin_build))
    adobe_air_unzip('{0}/iOS'.format(dir_plugin_build), '{0}/AdjustTest.swc'.format(dir_plugin_build))
    adobe_air_unzip('{0}/Android-x86'.format(dir_plugin_build), '{0}/AdjustTest.swc'.format(dir_plugin_build))
    adobe_air_unzip('{0}/iOS-x86'.format(dir_plugin_build), '{0}/AdjustTest.swc'.format(dir_plugin_build))
    copy_file('{0}/platformoptions_android_test.xml'.format(dir_plugin_src), '{0}/Android/platformoptions_android_test.xml'.format(dir_plugin_build))
    copy_file('{0}/platformoptions_android_test.xml'.format(dir_plugin_src), '{0}/Android64/platformoptions_android_test.xml'.format(dir_plugin_build))
    copy_file('{0}/platformoptions_ios_test.xml'.format(dir_plugin_src), '{0}/iOS/platformoptions_ios_test.xml'.format(dir_plugin_build))
    copy_file('{0}/platformoptions_android_test.xml'.format(dir_plugin_src), '{0}/Android-x86/platformoptions_android_test.xml'.format(dir_plugin_build))
    copy_file('{0}/platformoptions_ios_test.xml'.format(dir_plugin_src), '{0}/iOS-x86/platformoptions_ios_test.xml'.format(dir_plugin_build))
    copy_file('{0}/extension.xml'.format(dir_plugin_src), '{0}/extension.xml'.format(dir_plugin_build))
    change_dir(dir_plugin_build)
    adobe_air_adt_test(dir_root, dir_plugin_build, version)

# Build ANEs of the plugins from the 'plugins' directory. A plugin is an ActionScript stub class and an
# empty Android extension whose platform options add the Google libraries as Gradle dependencies.
def build_ane_plugins():
    path_air_sdk = get_env_variable('AIR_SDK_PATH')
    dir_plugins  = '{0}/plugins'.format(dir_root)

    for plugin in sorted(os.listdir(dir_plugins)):
        dir_plugin = '{0}/{1}'.format(dir_plugins, plugin)
        if not os.path.isdir(dir_plugin):
            continue

        # Extension ID, name and version are taken from the extension descriptor.
        descriptor     = open('{0}/extension.xml'.format(dir_plugin)).read()
        package        = re.search('<id>(.*)</id>', descriptor).group(1)
        name           = re.search('<nativeLibrary>(.*)\\.jar</nativeLibrary>', descriptor).group(1)
        version_plugin = re.search('<versionNumber>(.*)</versionNumber>', descriptor).group(1)
        file_ane       = '{0}-{1}.ane'.format(name, version_plugin)
        file_swc       = 'build/{0}.swc'.format(name)

        debug_green('Building {0} ...'.format(file_ane))
        change_dir(dir_plugin)
        recreate_dir('build')
        recreate_dir('build/Android')
        recreate_dir('build/default')
        recreate_dir('build/classes')

        execute_command(['{0}/bin/compc'.format(path_air_sdk), '-source-path', 'src', '-external-library-path',
            '{0}/frameworks/libs/air/airglobal.swc'.format(path_air_sdk), '-include-classes', '{0}.{1}'.format(package, name),
            '-output', file_swc])
        adobe_air_unzip('build/Android', file_swc)
        adobe_air_unzip('build/default', file_swc)

        execute_command(['javac', '--release', '8', '-Xlint:-options', '-cp',
            '{0}/lib/android/FlashRuntimeExtensions.jar'.format(path_air_sdk), '-d', 'build/classes',
            'android/src/{0}/{1}Extension.java'.format(package.replace('.', '/'), name)])
        execute_command(['jar', 'cf', 'build/Android/{0}.jar'.format(name), '-C', 'build/classes', '.'])

        execute_command(['{0}/bin/adt'.format(path_air_sdk), '-package', '-target', 'ane', '{0}/{1}'.format(dir_root, file_ane),
            'extension.xml', '-swc', file_swc,
            '-platform', 'Android-ARM', '-C', 'build/Android', '.', '-platformoptions', 'platformoptions_android.xml',
            '-platform', 'Android-ARM64', '-C', 'build/Android', '.', '-platformoptions', 'platformoptions_android.xml',
            '-platform', 'Android-x86', '-C', 'build/Android', '.', '-platformoptions', 'platformoptions_android.xml',
            '-platform', 'default', '-C', 'build/default', '.'])

        # Example and test apps use the plugins.
        for dir_app_lib in ['{0}/example/lib'.format(dir_root), '{0}/test/app/lib'.format(dir_root)]:
            remove_files_with_pattern('{0}-*.*.*.ane'.format(name), dir_app_lib)
            copy_file('{0}/{1}'.format(dir_root, file_ane), '{0}/{1}'.format(dir_app_lib, file_ane))
