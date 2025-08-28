import psutil

for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
    if 'node' in proc.info['name']:
        print(proc.info['pid'], proc.info['cmdline'])
