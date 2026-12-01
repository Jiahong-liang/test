"""Ida 產圖：Gemini API，一次一張，硬上限 220 次（玩家 2026/12/01：100→150→220，眼尾陰影每張 API 修兩次）（API 回 200 才算；HTTP 錯誤不算）。

金鑰：~/.config/gemini_ida_key（玩家自己放、chmod 600；Windows＝C:\\Users\\<你>\\.config\\gemini_ida_key；程式不印出金鑰）
用法（Mac：visual/.venv/bin/python；Windows：visual/.venv/Scripts/python.exe -X utf8）：
  PY visual/gen.py --models                      # 列出可用的產圖模型（不花額度）
  PY visual/gen.py PROMPT檔 輸出檔名 [--ref 參考圖 ...] [--model 名稱] [--dry-run]
產完自動：存到 visual/ida/、若有 visual/ida/master.* 就跑 face_check、記一行到 visual/ida_log.md。
"""
import argparse, base64, json, mimetypes, os, subprocess, sys, urllib.request, urllib.error
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
COUNT = ROOT / "gen_count.json"
LIMIT = 220
KEY_FILE = Path.home() / ".config" / "gemini_ida_key"
API = "https://generativelanguage.googleapis.com/v1beta"
DEFAULT_MODEL = "gemini-2.5-flash-image"


def key():
    if not KEY_FILE.exists():
        sys.exit(f"找不到金鑰檔 {KEY_FILE}")
    return KEY_FILE.read_text().strip()


def count():
    return json.loads(COUNT.read_text())["requests"] if COUNT.exists() else 0


def bump():
    n = count() + 1
    COUNT.write_text(json.dumps({"requests": n, "limit": LIMIT, "updated": datetime.now().isoformat(timespec="seconds")}))
    return n


def call(url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None,
                                 headers={"Content-Type": "application/json", "x-goog-api-key": key()})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        sys.exit(f"API 錯誤 {e.code}：{e.read().decode()[:500]}")


def list_models():
    data = call(f"{API}/models?pageSize=200")
    for m in data.get("models", []):
        if "image" in m["name"].lower():
            print(m["name"].removeprefix("models/"), "｜", m.get("displayName", ""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prompt", nargs="?")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--ref", nargs="*", default=[])
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--models", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if a.models:
        return list_models()
    if not (a.prompt and a.out):
        sys.exit(__doc__)

    text = Path(a.prompt).read_text(encoding="utf-8").strip()
    parts = [{"text": text}]
    for r in a.ref:
        mime = mimetypes.guess_type(r)[0] or "image/jpeg"
        parts.append({"inline_data": {"mime_type": mime, "data": base64.b64encode(Path(r).read_bytes()).decode()}})
    body = {"contents": [{"parts": parts}], "generationConfig": {"responseModalities": ["IMAGE"]}}

    used = count()
    print(f"已用 {used}/{LIMIT} 次｜模型 {a.model}｜參考圖 {len(a.ref)} 張｜prompt {len(text)} 字")
    if a.dry_run:
        return print("dry-run：沒有送出")
    if used >= LIMIT:
        sys.exit(f"已達上限 {LIMIT} 次，拒絕送出")

    data = call(f"{API}/models/{a.model}:generateContent", body)  # HTTP 錯誤（額度、儲值、金鑰）直接結束、不計
    n = bump()  # 回 200 才算一次（玩家 2026/12/01：沒產出、沒扣費的不算）
    img = None
    for c in data.get("candidates", []):
        for p in c.get("content", {}).get("parts", []):
            d = p.get("inline_data") or p.get("inlineData")
            if d:
                img = d
    if not img:
        sys.exit(f"第 {n} 次：沒有回傳圖片（{json.dumps(data)[:400]}）")
    ext = ".png" if "png" in (img.get("mime_type") or img.get("mimeType", "")) else ".jpg"
    out = ROOT / "ida" / (Path(a.out).stem + ext)
    out.write_bytes(base64.b64decode(img["data"]))
    print(f"第 {n}/{LIMIT} 次｜存到 {out}")

    check = "—"
    masters = list((ROOT / "ida").glob("master.*"))
    if masters:
        r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "face_check.py"), str(masters[0]), str(out)],
                           capture_output=True, text=True, encoding="utf-8",
                           env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        lines = [l for l in r.stdout.splitlines() if "相似度" in l or "⚠" in l or "✓" in l]
        print("\n".join(lines))
        check = " ".join(l.strip() for l in lines)[:120]
    with open(ROOT / "ida_log.md", "a", encoding="utf-8") as f:
        f.write(f"| api{n} | {datetime.now():%Y-%m-%d} | {Path(a.out).stem} | {Path(a.prompt).name} | "
                f"{' '.join(Path(r).name for r in a.ref) or '無'} | ida/{out.name} | {check} | 待判定（{a.model}） |\n")


if __name__ == "__main__":
    main()
