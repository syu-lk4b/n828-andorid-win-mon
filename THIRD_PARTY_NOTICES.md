# Third-party dependencies

The MIT license applies to this project's original source and documentation. It does not relicense installed vendor software.

- Android SDK Platform-Tools: distributed by Google under its own notices and SDK terms. Obtain it from https://developer.android.com/tools/releases/platform-tools. The local bundle retains its NOTICE.txt. It is excluded from the source export.
- iGC.Lite and its DLLs: proprietary vendor dependency. No vendor DLLs or installer are included in the source export. RGB is optional and limited to compatible hardware/API versions.
- Python: separately installed; see https://www.python.org/downloads/ and Python's license. No interpreter is redistributed here.
- NVIDIA driver / nvidia-smi: separately installed vendor software, not redistributed here.

The setup script discovers existing installations. It does not accept third-party license agreements or silently install drivers.
