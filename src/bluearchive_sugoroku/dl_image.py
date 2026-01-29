import os
import time
import requests
from bs4 import BeautifulSoup, NavigableString, Tag
from urllib.parse import urljoin

# ==========================================
# 設定エリア
# ==========================================
BASE_URL = "https://bluearchive.wikiru.jp/"
SAVE_DIR = "ba_maps"  # 保存先フォルダ名

# 取得したい範囲 (例: 11章〜12章)
TARGET_CHAPTERS = range(30, 31)
STAGES_PER_CHAPTER = 3
IS_HARD_MODE = True
SLEEP_TIME = 2.0
# ==========================================


def download_image(url, save_path):
    """画像をダウンロードするヘルパー関数"""
    try:
        # data-srcは相対パス(attach2/...)が多いため絶対パスに変換
        full_url = urljoin(BASE_URL, url)

        # ユーザーエージェントを設定（重要）
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }

        response = requests.get(full_url, headers=headers, timeout=15)
        if response.status_code == 200:
            with open(save_path, "wb") as f:
                f.write(response.content)
            return True
        else:
            print(f"     [Error] Status Code: {response.status_code}")
    except Exception as e:
        print(f"     [Error] {e}")
    return False


def scrape_maps_by_structure():

    print("Start scraping based on HTML structure...")

    for chapter in TARGET_CHAPTERS:
        for stage in range(1, STAGES_PER_CHAPTER + 1):

            # URL構築
            # Wikiの仕様に合わせて変更してください (?12章/12-1 等)
            if IS_HARD_MODE is True:
                page_query = f"?{chapter}章/H{chapter}-{stage}"
            else:
                page_query = f"?{chapter}章/{chapter}-{stage}"

            target_url = BASE_URL + page_query

            # 検索するステージ名の文字列 (例: "12-1")
            stage_str = f"{chapter}-{stage}"

            print(f"Processing: {target_url}")

            try:
                res = requests.get(target_url)
                if res.status_code != 200:
                    print("  -> Page not found.")
                    time.sleep(SLEEP_TIME)
                    continue

                soup = BeautifulSoup(res.content, "html.parser")

                # ---------------------------------------------------------
                # 構造ベースの特定ロジック
                # ---------------------------------------------------------
                found_img_url = None

                # 1. ステージ名を含む <h2> タグを探す
                # 例: <h2 id="...">12-1 | 川三波駅 ...</h2>
                target_h2 = None
                for h2 in soup.find_all("h2"):
                    # h2のテキストに "12-1" が含まれているか
                    if stage_str in h2.get_text():
                        target_h2 = h2
                        break

                if target_h2:
                    # 2. h2タグの「次の要素」を順に見ていき、最初の <p> タグを探す
                    # (間に <br> や <script> が入っている可能性があるため next_sibling をループする)

                    next_el = target_h2.next_sibling

                    while next_el:
                        # タグ要素の場合
                        if isinstance(next_el, Tag):
                            # <p>タグが見つかったら、その中の画像を探す
                            if next_el.name == "p":
                                img = next_el.find("img")
                                if img:
                                    # data-src を優先取得
                                    found_img_url = img.get("data-src") or img.get(
                                        "src"
                                    )
                                break  # 画像が見つかったのでループ終了

                            # もし次のセクション(h3など)に来てしまったら諦める
                            elif next_el.name in ["h2", "h3", "div"]:
                                break

                        # 次の要素へ進む
                        next_el = next_el.next_sibling

                # ---------------------------------------------------------
                # 保存処理
                # ---------------------------------------------------------
                if found_img_url:
                    # ダミー画像(base64)を除外するチェック
                    if "data:image" in found_img_url:
                        print("  -> Skipped: Only base64 src found (lazyload fail).")
                        continue

                    # ファイル名を決定 (例: 12-1.jpg)
                    # URLから拡張子を取得、なければ.jpg
                    ext = os.path.splitext(found_img_url.split("?")[0])[1]
                    if not ext:
                        ext = ".jpg"
                    if IS_HARD_MODE:
                        save_filename = f"H{stage_str}{ext}"
                    else:
                        save_filename = f"N{stage_str}{ext}"

                    save_path = os.path.join(SAVE_DIR, save_filename)

                    print(f"  -> Found structure match. Saving as: {save_filename}")
                    print(f"     URL: {found_img_url[:40]}...")

                    if download_image(found_img_url, save_path):
                        print("     Done.")
                    else:
                        print("     Failed.")
                else:
                    print(
                        f"  -> Target image structure (H2[{stage_str}] + P + IMG) not found."
                    )

            except Exception as e:
                print(f"Error processing {target_url}: {e}")

            time.sleep(SLEEP_TIME)


def scrape_blue_archive_maps():
    """ブルアカWikiからマップ画像をスクレイピングするメイン関数"""

    if not os.path.exists(SAVE_DIR):
        os.makedirs(SAVE_DIR)

    print(f"Start scraping to '{SAVE_DIR}'...")

    for chapter in TARGET_CHAPTERS:
        for stage in range(1, STAGES_PER_CHAPTER + 1):

            # ページURLの構築 (例: ?11章/11-1)
            page_query = f"?{chapter}章/{chapter}-{stage}"
            target_url = BASE_URL + page_query

            # 探すべき画像のファイル名パターン (例: N11-1.jpg)
            if IF_HARD_STAGE:
                target_filename = f"N{chapter:02}-{stage:02}.jpg"
            else:
                target_filename = f"H{chapter:02}-{stage:02}.jpg"

            print(f"Target: {target_url}")

            try:
                res = requests.get(target_url)
                if res.status_code != 200:
                    print("  -> Page not found.")
                    time.sleep(SLEEP_TIME)
                    continue

                soup = BeautifulSoup(res.content, "html.parser")

                # ---------------------------------------------------------
                # 画像特定ロジック
                # ---------------------------------------------------------
                found_img = None

                # ページ内の全画像を確認
                for img in soup.find_all("img"):
                    alt_text = img.get("alt", "")
                    title_text = img.get("title", "")

                    # alt または title にターゲットファイル名が含まれているか確認
                    if target_filename in alt_text or target_filename in title_text:
                        found_img = img
                        break

                if found_img:
                    # lazyload対応: data-src を優先して取得、なければ src を取得
                    img_src = found_img.get("data-src") or found_img.get("src")

                    if img_src:
                        print(f"  -> Found image: {target_filename}")

                        save_path = os.path.join(SAVE_DIR, target_filename)

                        if download_image(img_src, save_path):
                            print("     Download Complete.")
                        else:
                            print("     Download Failed.")
                    else:
                        print("  -> Image tag found, but no src/data-src.")
                else:
                    print(f"  -> Image '{target_filename}' not found on page.")

            except Exception as e:
                print(f"Error processing {target_url}: {e}")

            # 待機
            time.sleep(SLEEP_TIME)
