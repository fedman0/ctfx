#!/usr/bin/env python3
import socket, subprocess, urllib.request, re, time, tempfile, os, sys

CTF_HOST = 'chrome-150.v8ctf.ctfcompetition.com'
CTF_PORT = 1337
TARGET_URL = 'https://fedman0.github.io/ctfx/'

print(f'[*] Connecting to {CTF_HOST}:{CTF_PORT}')
pow_script = urllib.request.urlopen('https://goo.gle/kctf-pow', timeout=30).read()
with tempfile.NamedTemporaryFile(mode='wb', suffix='.py', delete=False) as f:
    f.write(pow_script)
    pow_path = f.name

try:
    sock = socket.create_connection((CTF_HOST, CTF_PORT), timeout=60)
    sock.settimeout(60)
    buf = b''
    challenge = None
    solution = None

    while True:
        try:
            chunk = sock.recv(4096)
        except socket.timeout:
            print('[!] Read timeout')
            break
        if not chunk:
            break
        buf += chunk
        sys.stdout.write(chunk.decode('utf-8', errors='replace'))
        sys.stdout.flush()

        decoded = buf.decode('utf-8', errors='replace')
        if not challenge:
            m = re.search(r'solve (s\.[A-Za-z0-9/+=.]+)', decoded)
            if m:
                challenge = m.group(1)
                print(f'\n[*] PoW challenge: {challenge}')
                result = subprocess.run(
                    ['python3', pow_path, 'solve', challenge],
                    capture_output=True, text=True, timeout=120)
                solution = result.stdout.strip()
                if not solution:
                    print(f'[!] Solver failed: {result.stderr}')
                    break
                print(f'[*] Solution: {solution[:60]}')

        if solution and b'Solution?' in buf:
            sock.sendall((solution + '\n').encode())
            print('[*] Solution sent, waiting...')
            time.sleep(3)
            print(f'[*] Sending URL: {TARGET_URL}')
            sock.sendall((TARGET_URL + '\n').encode())
            print('[*] URL sent — waiting up to 60s for Chrome to run...')
            sock.settimeout(90)
            try:
                while True:
                    chunk = sock.recv(4096)
                    if not chunk:
                        break
                    text = chunk.decode('utf-8', errors='replace')
                    sys.stdout.write(text)
                    sys.stdout.flush()
                    if 'CTF{' in text or 'flag{' in text.lower():
                        print('\n[!] FLAG FOUND!')
            except socket.timeout:
                print('[*] Timeout after URL submission')
            break

    sock.close()
    print('[*] Done.')
finally:
    try:
        os.unlink(pow_path)
    except:
        pass
