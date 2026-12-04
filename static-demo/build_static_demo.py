"""Dựng bản web tĩnh mở là chạy tức thì (không phụ thuộc Pyodide/WASM hay CDN nặng) vào thư mục dist/.

    python static-demo/build_static_demo.py [thư_mục_đầu_ra]

Kết quả: index.html + css/js của App + demo-engine.js (chạy hoàn toàn bằng JavaScript thuần trong trình duyệt).
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist"
VER = "6"


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    pub = ROOT / "tier3-client-app" / "public"

    shutil.copytree(pub / "css", OUT / "css")
    shutil.copytree(pub / "js", OUT / "js")
    shutil.copy(ROOT / "static-demo" / "demo-engine.js", OUT / "demo-engine.js")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")

    manifest = json.loads((pub / "manifest.json").read_text(encoding="utf-8"))
    manifest["start_url"] = "./"
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    html = (pub / "index.html").read_text(encoding="utf-8")
    html = html.replace('href="/css/style.css"', f'href="css/style.css?v={VER}"')
    html = html.replace('href="/manifest.json"', 'href="manifest.json"')
    # Cho font Google tải không chặn render phòng trường hợp mạng chậm/chặn ngoài Việt Nam
    html = html.replace(
        '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet" />',
        '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet" media="print" onload="this.media=\'all\'" />',
    )
    html = html.replace(
        '<script src="/js/app.js"></script>',
        f'<script src="demo-engine.js?v={VER}"></script>\n  <script src="js/app.js?v={VER}"></script>',
    )
    html = html.replace("<title>", "<title>[Demo] ", 1)
    (OUT / "index.html").write_text(html, encoding="utf-8")

    (OUT / "README.md").write_text(
        "# SmartSwapEV — Bản dùng thử trực tiếp trên trình duyệt\n\n"
        "Mở thẳng không cần cài đặt hay đăng nhập GitHub. Toàn bộ giao diện Khách hàng, Admin NOC, "
        "tủ đổi pin & mô phỏng BMS/sự cố chạy trực tiếp trong trình duyệt bằng JavaScript thuần.\n\n"
        "- **Khách hàng:** bấm nút **🚀 Dùng thử ngay** trên màn hình đăng nhập (tự tạo tài khoản + 50.000đ + 1 pin) hoặc chọn tài khoản mẫu.\n"
        "- **Admin NOC:** `admin@gmail.com` / `admin`\n"
        "- **Mã nguồn đầy đủ (3 tầng Python + ESP32):** https://github.com/nguhuy811-crypto/smartswapev-iot\n",
        encoding="utf-8",
    )
    print(f"OK -> {OUT}  ({sum(1 for _ in OUT.rglob('*') if _.is_file())} file)")


if __name__ == "__main__":
    main()
