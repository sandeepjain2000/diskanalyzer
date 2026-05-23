Purpose
-------
Disk usage scanner and simple folder browser: Python scripts plus HTML wireframe and generated disk_analyzer_output.

How to use
----------
1. Run disk_scanner.py or folder_browser.py with Python 3 from this directory; use f1.bat on Windows if it wraps your usual command line.
2. Open disk_analyzer_wireframe.html in a browser to review the UI concept; newer outputs land under disk_analyzer_output/.
3. logs_and_reports/ holds run logs; inspect them when a scan fails or paths are denied by the OS.
4. Run heavy scans off peak hours on laptops; exclude network drives if they are slow or unreliable.
