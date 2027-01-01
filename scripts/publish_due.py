"""
_scheduled/<slug>/ に置いた記事のうち、時刻が来た物を articles/ へ移して build.py を実行する。
.github/workflows/publish-scheduled.yml が使う。

  python scripts/publish_due.py --wait 60   # 60 分以内に出す記事があれば、その時刻まで待つ (公開はしない)
  python scripts/publish_due.py             # 時刻が来た記事を公開の形にして、コミットする物を git add する

meta.json の publish_at に、出す時刻を書く (例: "2027-01-01T14:00:00+09:00")。date はその日付に合わせる。
"""
import argparse
import glob
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def load():
    items = []
    for path in glob.glob(os.path.join(ROOT, '_scheduled', '*', 'meta.json')):
        slug = os.path.basename(os.path.dirname(path))
        with open(path, encoding='utf-8') as f:
            meta = json.load(f)
        at = datetime.fromisoformat(meta['publish_at'])
        if at.tzinfo is None:
            sys.exit(f'{slug}: publish_at に +09:00 を付けてください')
        if meta['publish_at'][:10] != meta['date']:
            sys.exit(f'{slug}: date を publish_at の日付に合わせてください')
        if os.path.exists(os.path.join(ROOT, 'articles', slug)):
            sys.exit(f'{slug}: articles/ に同じ名前の記事があります')
        items.append((at, slug, meta['title']))
    return sorted(items)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--wait', type=int, metavar='MIN')
    args = ap.parse_args()
    now = datetime.now(timezone.utc)
    items = load()

    if args.wait is not None:
        ahead = [(at - now).total_seconds() for at, _, _ in items]
        if any(s <= 0 for s in ahead):
            return    # もう時刻の来た記事があるので、待たずに出す
        soon = [s for s in ahead if s <= args.wait * 60]
        if soon:
            print(f'{soon[0]:.0f} 秒待つ', flush=True)
            time.sleep(soon[0] + 1)
        return

    due = [(slug, title) for at, slug, title in items if at <= now]
    if not due:
        print('出す記事はない')
        return
    for slug, _ in due:
        subprocess.run(['git', 'mv', f'_scheduled/{slug}', f'articles/{slug}'], cwd=ROOT, check=True)
    import build
    build.build()
    # 既存の card.jpg などは、Pillow の版が違うと中身が変わるので入れない
    subprocess.run(['git', 'add', '--', 'index.html', 'archive.html', 'articles/*/index.html',
                    *(f'articles/{slug}' for slug, _ in due)], cwd=ROOT, check=True)
    message = '記事を公開: ' + '、'.join(title for _, title in due)
    subprocess.run(['git', 'commit', '-m', message], cwd=ROOT, check=True)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
