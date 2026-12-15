import argparse, json, os, subprocess, sys

def main():
    ap = argparse.ArgumentParser(description='Publish untracked vault videos once OAuth is refreshed')
    ap.add_argument('--mode', choices=['short', 'full', 'both'], default='both')
    ap.add_argument('--count', type=int, default=3)
    ap.add_argument('--execute', action='store_true', help='Actually call auto_publish_vault_queue.py')
    args = ap.parse_args()
    root = os.getcwd()
    mf = os.path.join(root, 'reports', 'Untracked_Vault_Queue_Manifest.json')
    if not os.path.exists(mf):
        print('[ERR] Missing Untracked_Vault_Queue_Manifest.json')
        sys.exit(1)
    d = json.load(open(mf, 'r', encoding='utf-8-sig', errors='ignore'))
    print(f"[READY QUEUE] untracked_shorts={len(d.get('untracked_shorts') or [])} | untracked_full={len(d.get('untracked_full') or [])}")
    if not args.execute:
        print('[STAGED] Pass --execute after refreshing YouTube OAuth token.')
        return
    pub = os.path.join(root, 'Modules', 'auto_publish_vault_queue.py')
    if args.mode in ('short', 'both'):
        subprocess.run([sys.executable, pub, '--mode', 'short', '--count', str(args.count)], cwd=root, check=False)
    if args.mode in ('full', 'both'):
        subprocess.run([sys.executable, pub, '--mode', 'full', '--count', str(args.count)], cwd=root, check=False)

if __name__ == '__main__':
    main()
