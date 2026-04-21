"""
裁图 GUI: 对 cascade JSON 里 has_image=true 的题目手动框选裁切图片.

用法:
    python backend/scripts/crop_images_gui.py [<json_path>...] [选项]

    <json_path>  一个或多个 cascade JSON; 省略则默认加载
                 data/questions_raw/*.json + data/explanations_raw/*.json
    --all        浏览全部题目 (默认仅显示 has_image=true 且未裁切的)
    --redo       含已裁过的 (仅在默认模式下生效)

    项间切换: 顶栏下拉框选择年份/分类

输出:
    裁切图: data/images/{questions|explanations}/{year}/{number}.png
    同时把 image_path (相对 backend/ 的路径) 写回 JSON.

操作:
    鼠标拖拽         : 画选框
    滚轮 / ↑↓       : 当前页内上下滚动
    Shift+滚轮       : 左右滚动
    [   或  ←Page    : 上一页 (PDF 级别, 不切题)
    ]   或  →Page    : 下一页
    S / 回车         : 保存当前选框并跳下一题 (并同步修正 page_idx)
    A               : 保存当前选框, 停留在本题继续加图
    N / PageDown    : 下一题
    P / PageUp      : 上一题
    R               : 清除当前选框
    D               : 删除本题已有的全部裁图 (谨慎)
    Q / Esc         : 退出 (会先保存 JSON)
"""
from __future__ import annotations

import argparse
import json
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from PIL import Image, ImageTk

BACKEND_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BACKEND_DIR / "data"


def detect_kind(json_path: Path) -> tuple[str, Path, str]:
    """返回 (kind, pages_dir, items_key)."""
    p = str(json_path).replace("\\", "/")
    if "questions_raw" in p:
        return "questions", DATA_DIR / "pdf_pages", "questions"
    if "explanations_raw" in p:
        return "explanations", DATA_DIR / "pdf_pages_analysis", "explanations"
    raise SystemExit(f"无法从路径推断类型: {json_path}")


class CropApp:
    # 画布可视区 (超过则滚动)
    VIEW_W = 1100
    VIEW_H = 820
    # 缩放上下界
    SCALE_MIN = 0.3
    SCALE_MAX = 2.0

    def __init__(self, root: tk.Tk, json_paths: list[Path], show_all: bool, redo: bool) -> None:
        self.root = root
        self.json_paths = json_paths
        self.show_all = show_all
        self.redo = redo
        self.current_json_idx = 0

        # 状态 (具体值在 _load_json 里初始化)
        self.json_path: Path | None = None
        self.doc: dict = {}
        self.year = None
        self.items_all: list = []
        self.items_key = ""
        self.kind = ""
        self.pages_dir = DATA_DIR
        self.pages_root = DATA_DIR
        self.out_dir = DATA_DIR
        self.indices: list[int] = []
        self.cursor = 0
        self.max_page = 1
        self.current_page = 1
        self.photo: ImageTk.PhotoImage | None = None
        self.orig_img: Image.Image | None = None
        self.scale = 1.0
        self.rect_id: int | None = None
        self.drag_start: tuple[float, float] | None = None
        self.sel_box: tuple[int, int, int, int] | None = None

        self._build_ui()
        self._load_json(0)

    # ---------- UI ----------
    def _build_ui(self) -> None:
        self.root.title("裁图 GUI")

        # 文件选择条
        file_bar = tk.Frame(self.root)
        file_bar.pack(side=tk.TOP, fill=tk.X)
        tk.Label(file_bar, text="文件: ").pack(side=tk.LEFT, padx=(8, 0))
        self.file_var = tk.StringVar()
        self.file_combo = ttk.Combobox(
            file_bar, textvariable=self.file_var, state="readonly", width=50
        )
        self.file_combo.pack(side=tk.LEFT, padx=4)
        self.file_combo.bind("<<ComboboxSelected>>", self._on_file_selected)
        tk.Button(file_bar, text="←文件", command=self.prev_file).pack(side=tk.LEFT, padx=2)
        tk.Button(file_bar, text="文件→", command=self.next_file).pack(side=tk.LEFT, padx=2)

        top = tk.Frame(self.root)
        top.pack(side=tk.TOP, fill=tk.X)
        self.info_lbl = tk.Label(top, text="", anchor="w", justify="left", font=("Consolas", 10))
        self.info_lbl.pack(side=tk.LEFT, padx=8, pady=4, fill=tk.X, expand=True)

        btns = tk.Frame(self.root)
        btns.pack(side=tk.TOP, fill=tk.X)
        for text, cmd in [
            ("← 上题 (P)", self.prev_item),
            ("下题 → (N)", self.next_item),
            ("保存+下一 (S)", self.save_and_next),
            ("追加图 (A)", self.save_and_stay),
            ("清选框 (R)", self.clear_rect),
            ("删本题全部图 (D)", self.delete_current_crops),
            ("缩小 -", lambda: self.zoom(0.8)),
            ("放大 +", lambda: self.zoom(1.25)),
            ("退出 (Q)", self.quit_app),
        ]:
            tk.Button(btns, text=text, command=cmd).pack(side=tk.LEFT, padx=2, pady=2)

        nav = tk.Frame(self.root)
        nav.pack(side=tk.TOP, fill=tk.X)
        tk.Label(nav, text="页面: ").pack(side=tk.LEFT, padx=(8, 0))
        tk.Button(nav, text="←页 [", command=self.prev_page).pack(side=tk.LEFT, padx=2)
        tk.Button(nav, text="页→ ]", command=self.next_page).pack(side=tk.LEFT, padx=2)
        tk.Label(nav, text="  跳页:").pack(side=tk.LEFT)
        self.page_var = tk.StringVar()
        page_entry = tk.Entry(nav, textvariable=self.page_var, width=5)
        page_entry.pack(side=tk.LEFT)
        page_entry.bind("<Return>", lambda _e: self.jump_to_page())
        tk.Button(nav, text="GO", command=self.jump_to_page).pack(side=tk.LEFT, padx=2)
        tk.Label(nav, text="       跳题号:").pack(side=tk.LEFT)
        self.jump_var = tk.StringVar()
        jump_entry = tk.Entry(nav, textvariable=self.jump_var, width=6)
        jump_entry.pack(side=tk.LEFT)
        jump_entry.bind("<Return>", lambda _e: self.jump_to_number())
        tk.Button(nav, text="跳转", command=self.jump_to_number).pack(side=tk.LEFT, padx=2)

        # 带滚动条的画布
        canvas_frame = tk.Frame(self.root)
        canvas_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        self.canvas = tk.Canvas(
            canvas_frame, bg="#222", cursor="cross",
            width=self.VIEW_W, height=self.VIEW_H,
        )
        vbar = tk.Scrollbar(canvas_frame, orient=tk.VERTICAL, command=self.canvas.yview)
        hbar = tk.Scrollbar(canvas_frame, orient=tk.HORIZONTAL, command=self.canvas.xview)
        self.canvas.configure(yscrollcommand=vbar.set, xscrollcommand=hbar.set)
        vbar.pack(side=tk.RIGHT, fill=tk.Y)
        hbar.pack(side=tk.BOTTOM, fill=tk.X)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        # 滚轮翻页
        self.canvas.bind("<MouseWheel>", self._on_wheel)
        self.canvas.bind("<Shift-MouseWheel>", self._on_wheel_x)

        self.root.bind("<Key>", self.on_key)
        self.root.protocol("WM_DELETE_WINDOW", self.quit_app)

    def _on_wheel(self, ev: tk.Event) -> None:
        self.canvas.yview_scroll(int(-ev.delta / 120), "units")

    def _on_wheel_x(self, ev: tk.Event) -> None:
        self.canvas.xview_scroll(int(-ev.delta / 120), "units")

    def _scan_max_page(self) -> int:
        if not self.pages_root.exists():
            return 1
        pngs = sorted(self.pages_root.glob("page_*.png"))
        return max((int(p.stem.split("_")[-1]) for p in pngs), default=1)

    # ---------- 多 JSON 切换 ----------
    def _file_label(self, path: Path) -> str:
        """生成下拉框的标签, 含进度."""
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return f"{path.name}  (读取失败)"
        kind_name = "题目" if "questions_raw" in str(path) else "解析"
        year = doc.get("year", "?")
        key = "questions" if "questions_raw" in str(path) else "explanations"
        items = doc.get(key, [])
        has_img = [it for it in items if it.get("has_image")]
        done = sum(1 for it in has_img if (it.get("image_paths") or it.get("image_path")))
        return f"{year} {kind_name}  [{done}/{len(has_img)}]  {path.name}"

    def _refresh_combo(self) -> None:
        labels = [self._file_label(p) for p in self.json_paths]
        self.file_combo["values"] = labels
        if 0 <= self.current_json_idx < len(labels):
            self.file_combo.current(self.current_json_idx)

    def _on_file_selected(self, _ev: tk.Event) -> None:
        idx = self.file_combo.current()
        if idx >= 0 and idx != self.current_json_idx:
            self._load_json(idx)

    def prev_file(self) -> None:
        if self.current_json_idx > 0:
            self._load_json(self.current_json_idx - 1)

    def next_file(self) -> None:
        if self.current_json_idx < len(self.json_paths) - 1:
            self._load_json(self.current_json_idx + 1)

    def _load_json(self, idx: int) -> None:
        # 先落盘当前文件
        if self.json_path is not None:
            self._write_json()
        path = self.json_paths[idx]
        try:
            self.kind, self.pages_dir, self.items_key = detect_kind(path)
        except SystemExit as e:
            messagebox.showerror("错误", str(e))
            return
        self.json_path = path
        self.current_json_idx = idx
        self.doc = json.loads(path.read_text(encoding="utf-8"))
        self.year = self.doc.get("year")
        self.items_all = self.doc.get(self.items_key, [])
        # 迁移 image_path -> image_paths
        for it in self.items_all:
            if "image_path" in it and "image_paths" not in it:
                val = it.pop("image_path")
                it["image_paths"] = [val] if val else []
        # 建索引
        if self.show_all:
            self.indices = list(range(len(self.items_all)))
        else:
            self.indices = [
                i for i, it in enumerate(self.items_all)
                if it.get("has_image") and (self.redo or not it.get("image_paths"))
            ]
        self.cursor = 0
        self.out_dir = DATA_DIR / "images" / self.kind / str(self.year)
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self.pages_root = self.pages_dir / str(self.year)
        self.max_page = self._scan_max_page()
        self.current_page = 1

        self.root.title(f"裁图 - {self.year} {self.kind}  ({idx + 1}/{len(self.json_paths)})")
        self._refresh_combo()

        if not self.indices:
            self.orig_img = None
            self.canvas.delete("all")
            self.info_lbl.config(
                text=f"{self.year} {self.kind}: 无待裁图项 (或已全部完成), 请切换到下一个文件"
            )
            return
        self._load_current()

    def on_key(self, ev: tk.Event) -> None:
        # 跳转输入框中播翻页热键会有干扰, 只在画布焦点下响应
        if isinstance(ev.widget, tk.Entry):
            return
        k = ev.keysym.lower()
        if k in ("s", "return"):
            self.save_and_next()
        elif k == "a":
            self.save_and_stay()
        elif k in ("n", "next"):  # next = PageDown
            self.next_item()
        elif k in ("p", "prior"):  # prior = PageUp
            self.prev_item()
        elif k == "up":
            self.canvas.yview_scroll(-3, "units")
        elif k == "down":
            self.canvas.yview_scroll(3, "units")
        elif k == "left":
            self.prev_item()
        elif k == "right":
            self.next_item()
        elif k == "r":
            self.clear_rect()
        elif k == "d":
            self.delete_current_crops()
        elif k == "bracketleft":
            self.prev_page()
        elif k == "bracketright":
            self.next_page()
        elif k in ("q", "escape"):
            self.quit_app()

    # ---------- 加载 ----------
    def _load_current(self) -> None:
        """切题时调用: 将页面重置为 item.page_idx."""
        item = self.items_all[self.indices[self.cursor]]
        self.current_page = int(item.get("page_idx") or 1)
        self._load_page()

    def _load_page(self) -> None:
        self.clear_rect()
        item = self.items_all[self.indices[self.cursor]]
        page_png = self.pages_root / f"page_{self.current_page:02d}.png"
        if not page_png.exists():
            messagebox.showerror("错误", f"页面图不存在: {page_png}")
            self.orig_img = None
            self.canvas.delete("all")
            self._update_info(item, page_png, loaded=False)
            return

        self.orig_img = Image.open(page_png)
        w, _ = self.orig_img.size
        self.scale = min(self.VIEW_W / w, 1.0)
        self._redraw_image()
        self._update_info(item, page_png, loaded=True)

    def prev_page(self) -> None:
        if self.current_page > 1:
            self.current_page -= 1
            self._load_page()

    def next_page(self) -> None:
        if self.current_page < self.max_page:
            self.current_page += 1
            self._load_page()

    def jump_to_page(self) -> None:
        s = self.page_var.get().strip()
        if not s.isdigit():
            return
        p = int(s)
        if 1 <= p <= self.max_page:
            self.current_page = p
            self._load_page()

    def _redraw_image(self) -> None:
        if self.orig_img is None:
            return
        w, h = self.orig_img.size
        disp_w, disp_h = int(w * self.scale), int(h * self.scale)
        disp = self.orig_img.resize((disp_w, disp_h), Image.LANCZOS)
        self.photo = ImageTk.PhotoImage(disp)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor=tk.NW, image=self.photo)
        self.canvas.config(scrollregion=(0, 0, disp_w, disp_h))

    def zoom(self, factor: float) -> None:
        new = max(self.SCALE_MIN, min(self.SCALE_MAX, self.scale * factor))
        if abs(new - self.scale) < 1e-3:
            return
        self.scale = new
        self.clear_rect()
        self._redraw_image()

    def _update_info(self, item: dict, page_png: Path, loaded: bool) -> None:
        total = len(self.indices)
        paths = item.get("image_paths") or []
        existing = f"{len(paths)} 张" if paths else "—"
        desc = item.get("image_desc") or ""
        json_page = item.get("page_idx")
        hint = "" if json_page == self.current_page else " ⚠"
        self.info_lbl.config(
            text=(
                f"[{self.cursor + 1}/{total}]  "
                f"{self.year} 题 {item.get('number')}  "
                f"页面 {self.current_page}/{self.max_page}{hint}  "
                f"(JSON page_idx={json_page})  "
                f"scale={self.scale:.2f}  "
                f"| 已有: {existing}  "
                f"| 描述: {desc}"
                f"{'' if loaded else '  <页面图缺失>'}"
            )
        )

    # ---------- 画框 ----------
    def _canvas_xy(self, ev: tk.Event) -> tuple[float, float]:
        """将 widget 坐标转成画布内容坐标 (含滚动偏移)."""
        return self.canvas.canvasx(ev.x), self.canvas.canvasy(ev.y)

    def on_press(self, ev: tk.Event) -> None:
        if self.orig_img is None:
            return
        x, y = self._canvas_xy(ev)
        self.drag_start = (x, y)
        if self.rect_id:
            self.canvas.delete(self.rect_id)
        self.rect_id = self.canvas.create_rectangle(
            x, y, x, y, outline="#ff3355", width=2
        )

    def on_drag(self, ev: tk.Event) -> None:
        if self.drag_start is None or self.rect_id is None:
            return
        x0, y0 = self.drag_start
        x, y = self._canvas_xy(ev)
        self.canvas.coords(self.rect_id, x0, y0, x, y)

    def on_release(self, ev: tk.Event) -> None:
        if self.drag_start is None:
            return
        x0, y0 = self.drag_start
        x1, y1 = self._canvas_xy(ev)
        self.drag_start = None
        if abs(x1 - x0) < 4 or abs(y1 - y0) < 4:
            self.clear_rect()
            return
        lo_x, hi_x = sorted([x0, x1])
        lo_y, hi_y = sorted([y0, y1])
        self.sel_box = (
            int(lo_x / self.scale),
            int(lo_y / self.scale),
            int(hi_x / self.scale),
            int(hi_y / self.scale),
        )

    def clear_rect(self) -> None:
        if self.rect_id:
            self.canvas.delete(self.rect_id)
        self.rect_id = None
        self.drag_start = None
        self.sel_box = None

    # ---------- 导航/保存 ----------
    def prev_item(self) -> None:
        if self.cursor > 0:
            self.cursor -= 1
            self._load_current()

    def next_item(self) -> None:
        if self.cursor < len(self.indices) - 1:
            self.cursor += 1
            self._load_current()
        else:
            messagebox.showinfo("完成", "已到最后一题")

    def _save_current_crop(self) -> bool:
        if self.orig_img is None or self.sel_box is None:
            messagebox.showwarning("提示", "请先拖拽画一个选框")
            return False
        item = self.items_all[self.indices[self.cursor]]
        number = str(item.get("number"))
        paths: list[str] = item.setdefault("image_paths", [])
        seq = len(paths) + 1
        fname = f"{number}.png" if seq == 1 else f"{number}_{seq}.png"
        out = self.out_dir / fname
        crop = self.orig_img.crop(self.sel_box)
        crop.save(out)
        rel = out.relative_to(BACKEND_DIR).as_posix()
        paths.append(rel)
        if not item.get("has_image"):
            item["has_image"] = True
            if not item.get("image_desc"):
                item["image_desc"] = "(手动补图)"
        # 用实际裁图所在页修正 page_idx
        item["page_idx"] = self.current_page
        self._write_json()
        return True

    def save_and_next(self) -> None:
        if self._save_current_crop():
            self._refresh_combo()
            self.next_item()

    def save_and_stay(self) -> None:
        if self._save_current_crop():
            self.clear_rect()
            item = self.items_all[self.indices[self.cursor]]
            page_png = self.pages_root / f"page_{self.current_page:02d}.png"
            self._update_info(item, page_png, loaded=True)
            self._refresh_combo()

    def delete_current_crops(self) -> None:
        item = self.items_all[self.indices[self.cursor]]
        paths = item.get("image_paths") or []
        if not paths:
            return
        if not messagebox.askyesno("确认", f"删除题 {item.get('number')} 的 {len(paths)} 张裁图?"):
            return
        for rel in paths:
            try:
                (BACKEND_DIR / rel).unlink(missing_ok=True)
            except Exception:
                pass
        item["image_paths"] = []
        self._write_json()
        page_png = self.pages_root / f"page_{self.current_page:02d}.png"
        self._update_info(item, page_png, loaded=True)
        self._refresh_combo()

    def jump_to_number(self) -> None:
        target = self.jump_var.get().strip()
        if not target:
            return
        norm = target.lstrip("0") or "0"
        for pos, idx in enumerate(self.indices):
            num = str(self.items_all[idx].get("number", "")).lstrip("0") or "0"
            if num == norm:
                self.cursor = pos
                self._load_current()
                return
        messagebox.showwarning("提示", f"题号 {target} 不在当前列表中 (加 --all 浏览全部)")

    def _write_json(self) -> None:
        if self.json_path is None:
            return
        self.json_path.write_text(
            json.dumps(self.doc, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def quit_app(self) -> None:
        self._write_json()
        self.root.destroy()


def _discover_jsons() -> list[Path]:
    paths = sorted((DATA_DIR / "questions_raw").glob("*_cascade.json"))
    paths += sorted((DATA_DIR / "explanations_raw").glob("*_cascade.json"))
    return paths


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("json_paths", type=Path, nargs="*",
                    help="一个或多个 JSON; 省略则自动加载 questions_raw+explanations_raw")
    ap.add_argument("--all", action="store_true", help="浏览全部题目 (不仅 has_image=true)")
    ap.add_argument("--redo", action="store_true", help="含已有 image_paths 的项")
    args = ap.parse_args()
    paths: list[Path] = list(args.json_paths) if args.json_paths else _discover_jsons()
    missing = [p for p in paths if not p.exists()]
    if missing:
        raise SystemExit(f"JSON 不存在: {missing}")
    if not paths:
        raise SystemExit("未找到任何 cascade JSON")

    root = tk.Tk()
    CropApp(root, paths, show_all=args.all, redo=args.redo)
    root.mainloop()


if __name__ == "__main__":
    main()
