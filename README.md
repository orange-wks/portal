# orange-wks portal

orangeの活動・記事・作品をまとめるポータルサイト。
https://orangewks.com/

## ワークフロー

### 新しい記事を追加する

**Zenn の記事（ローカルファイルあり or なし）**
```bash
python scripts/import.py zenn <slug>
```

**Qiita の記事**
```bash
python scripts/import.py qiita <item-id>
```

**過去記事（archive セクションに入れる）**
```bash
python scripts/import.py zenn <slug> --section archive
python scripts/import.py qiita <item-id> --section archive
```

**日付を手動指定したい場合**
```bash
python scripts/import.py zenn <slug> --date 2026-01-15
```

### ランディングページを更新する

```bash
python build.py
```

記事の追加・削除・`meta.json` の変更後は必ず実行する。Pillow が必要（`pip install pillow`）。

`build.py` は次の物を作る。

- `index.html`: 最新の記事（幅 1000px 以上の表紙がある物）を先頭に大きく出し、残りをカードで並べる
- `archive.html`: 全記事の一覧
- `articles/<slug>/index.html`: `assets/article.css` を使う記事に、先頭、目次、「次に読む」を付ける。記事は `articles/_template.html` の形のまま書く。`<!-- portal:... -->` で囲まれた所は `build.py` が毎回書き直すので、手で直さない（題だけは、囲みの中の `<h1>` を直すとそのまま残る）
- `articles/<slug>/card.jpg`、`hero.jpg`: `cover.png` から作る軽い画像

### 時刻を決めて出す

記事を `articles/` ではなく `_scheduled/<slug>/` に置き、`meta.json` に出す時刻を書いて main に入れる。

```json
"date": "2027-01-01",
"publish_at": "2027-01-01T14:00:00+09:00"
```

`.github/workflows/publish-scheduled.yml` が、時刻に `articles/` へ移して `build.py` を実行し、公開する。起動は 6・10・14・18・22 時（日本時間）の前なので、時刻はこの 5 つから選ぶ。過ぎた時刻を書くと、main に入れた時にすぐ出る。

`_scheduled/` はサイトには出ないが、このリポジトリは公開なので、GitHub では読める。

### GitHub に push する

```bash
git add .
git commit -m "feat: <記事タイトル> を追加"
git push
```

## ディレクトリ構成

```
portal/
├── index.html              # ランディングページ（build.py が生成）
├── build.py                # index.html ビルドスクリプト
├── scripts/
│   └── import.py           # 記事インポートスクリプト
├── articles/
│   ├── <slug>/
│   │   ├── index.html      # 記事本文
│   │   ├── meta.json       # カード用メタデータ
│   │   ├── cover.png       # カバー画像（手動 or Nano Banana で生成）
│   │   └── card.jpg, hero.jpg  # build.py が cover.png から作る
│   └── ...
└── assets/
    ├── portal.css          # 共通の見た目（色、先頭、カード、メニュー）
    ├── article.css         # 記事の本文の見た目（portal.css を読み込む）
    ├── portal.js           # トップの絞り込み、目次の印
    ├── orange.png          # ロゴ画像
    └── covers/
        ├── zenn-default.png
        └── qiita-default.png
```

## meta.json の構造

```json
{
  "title": "記事タイトル",
  "description": "カードに表示する一行説明",
  "date": "2026-03-05",
  "tags": ["AI", "ClaudeCode"],
  "cover": "assets/ogp.jpg",
  "platform": "Zenn",
  "source_url": "https://zenn.dev/orangewk/articles/slug",
  "topic": "AI",
  "section": "recent"
}
```

`section` は `"recent"`（最近の投稿）、`"featured"`（「おすすめ」のボタンで出る記事）、`"archive"`（過去の活動。トップには出さない）。

`topic` は `"AI"`、`"開発"`、`"作品"`、`"考えごと"` のどれか。トップの絞り込みに使う。`archive` 以外の記事では必須で、無いと `build.py` が止まる。

`"hero": false` を書くと、表紙を先頭の大きな絵に使わない。題の文字が描き込まれた表紙に付ける。

記事の本文を持たない項目は、`"url"` に行き先を書く（`index.html` は置かない）。`http(s)://` で始まる行き先は新しいタブで、サイト内のページ（例: `"url": "mathdesk/"`）は同じタブで開く。

## カバー画像について

カバー画像がない場合はプラットフォーム別のデフォルト画像が使われる。
記事ごとに画像を用意する場合は `articles/<slug>/cover.png` に置いて
`meta.json` の `"cover"` を `"cover.png"` に変更する。

Nano Banana（Gemini画像生成）で作る場合:
```bash
NODE_PATH=prototype/node_modules npx tsx scripts/art/cli.ts \
  --prompt "..." \
  --output "art/generated/<name>.png" \
  --aspect-ratio "16:9"
```
生成後 `articles/<slug>/cover.png` にコピーして meta.json を更新。
