"""Build complete HUST KTPMUD Capstone Report (.docx and .md) in strict B&W Times New Roman."""

from __future__ import annotations

import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

BUILDER_DIR = Path(__file__).resolve().parent
if str(BUILDER_DIR) not in sys.path:
    sys.path.insert(0, str(BUILDER_DIR))

from report_content import (  # noqa: E402
    CH1,
    CH2,
    CH3_INTRO,
    CH4_INTRO,
    CH5,
    CH6,
    DATA_DICTIONARY,
    MERMAID_BLOCKS,
    META,
    RELATIONAL_GRID_CELLS,
    THREE_NF_TABLES,
    USE_CASES,
)

ROOT_DIR = BUILDER_DIR.parents[1]
ASSETS_DIR = ROOT_DIR / "docs" / "report_assets"
DIAG_DIR = ASSETS_DIR / "diagrams"
SHOT_DIR = ASSETS_DIR / "screenshots"
OUT_DOCX = ROOT_DIR / "docs" / "BaoCao_BTL_KTPMUD_SmartSwapEV_HUST.docx"
OUT_MD = ROOT_DIR / "docs" / "BaoCao_BTL_KTPMUD_SmartSwapEV_HUST.md"

BLACK = RGBColor(0, 0, 0)
THEME_FONT_ATTRS = ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme")
THEME_COLOR_ATTRS = ("w:themeColor", "w:themeTint", "w:themeShade")


def _enforce_rpr_times_black(r_pr) -> None:
    r_fonts = r_pr.find(qn("w:rFonts"))
    if r_fonts is None:
        r_fonts = OxmlElement("w:rFonts")
        r_pr.insert(0, r_fonts)
    for t_attr in THEME_FONT_ATTRS:
        if qn(t_attr) in r_fonts.attrib:
            del r_fonts.attrib[qn(t_attr)]
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        r_fonts.set(qn(attr), "Times New Roman")

    w_color = r_pr.find(qn("w:color"))
    if w_color is None:
        w_color = OxmlElement("w:color")
        r_pr.append(w_color)
    for t_attr in THEME_COLOR_ATTRS:
        if qn(t_attr) in w_color.attrib:
            del w_color.attrib[qn(t_attr)]
    w_color.set(qn("w:val"), "000000")


def set_run_font(run, size_pt: float = 13.0, bold: bool = False, italic: bool = False) -> None:
    run.font.name = "Times New Roman"
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = BLACK
    _enforce_rpr_times_black(run._r.get_or_add_rPr())


def configure_styles(doc: Document) -> None:
    styles_el = doc.styles.element
    doc_defaults = styles_el.find(qn("w:docDefaults"))
    if doc_defaults is not None:
        r_pr_def = doc_defaults.find(qn("w:rPrDefault"))
        if r_pr_def is None:
            r_pr_def = OxmlElement("w:rPrDefault")
            doc_defaults.insert(0, r_pr_def)
        r_pr = r_pr_def.find(qn("w:rPr"))
        if r_pr is None:
            r_pr = OxmlElement("w:rPr")
            r_pr_def.append(r_pr)
        _enforce_rpr_times_black(r_pr)

    style_specs = {
        "Normal": (13.0, False, False, 0, 6),
        "Heading 1": (14.0, True, False, 12, 8),
        "Heading 2": (13.0, True, False, 10, 4),
        "Heading 3": (13.0, True, True, 8, 4),
    }
    for s_name, (sz, is_bold, is_italic, sb, sa) in style_specs.items():
        if s_name not in doc.styles:
            continue
        st = doc.styles[s_name]
        st.font.name = "Times New Roman"
        st.font.size = Pt(sz)
        st.font.bold = is_bold
        st.font.italic = is_italic
        st.font.color.rgb = BLACK
        st.paragraph_format.space_before = Pt(sb)
        st.paragraph_format.space_after = Pt(sa)
        _enforce_rpr_times_black(st.element.get_or_add_rPr())

    for st in doc.styles:
        if hasattr(st, "font") and hasattr(st, "element"):
            r_pr = st.element.find(qn("w:rPr"))
            if r_pr is not None:
                _enforce_rpr_times_black(r_pr)

    for section in doc.sections:
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7)
        section.top_margin = Cm(2.0)
        section.bottom_margin = Cm(2.0)
        section.left_margin = Cm(3.0)
        section.right_margin = Cm(2.0)
        section.different_first_page_header_footer = True
        add_page_number_footer(section.footer)

    settings = doc.settings.element
    upd = OxmlElement("w:updateFields")
    upd.set(qn("w:val"), "true")
    settings.append(upd)


def add_page_number_footer(footer) -> None:
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r1 = p.add_run("Trang ")
    set_run_font(r1, size_pt=11.0)

    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")

    r_pg = p.add_run()
    set_run_font(r_pg, size_pt=11.0)
    r_pg._r.append(fld_begin)
    r_pg._r.append(instr)
    r_pg._r.append(fld_sep)
    r_pg._r.append(fld_end)


def set_cell_shading(cell, fill_hex: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    for old_shd in tc_pr.findall(qn("w:shd")):
        tc_pr.remove(old_shd)
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill_hex)
    tc_pr.append(shd)


def set_cell_margins(cell, top: int = 75, bottom: int = 75, left: int = 100, right: int = 100) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tc_mar.append(node)
    tc_pr.append(tc_mar)


def set_table_borders(table, color: str = "000000", sz: str = "4", none: bool = False) -> None:
    tbl_pr = table._tbl.tblPr
    for old_b in tbl_pr.findall(qn("w:tblBorders")):
        tbl_pr.remove(old_b)
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        if none:
            el.set(qn("w:val"), "none")
        else:
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), sz)
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), color)
        borders.append(el)
    tbl_pr.append(borders)


def mark_header_row(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    tr_pr.append(OxmlElement("w:tblHeader"))
    tr_pr.append(OxmlElement("w:cantSplit"))


def mark_cant_split(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    tr_pr.append(OxmlElement("w:cantSplit"))


def add_heading_hust(doc: Document, text: str, level: int = 1, centered: bool = False) -> None:
    p = doc.add_heading(level=level)
    p.paragraph_format.keep_with_next = True
    if centered or level == 1:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    else:
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(12 if level == 1 else (10 if level == 2 else 8))
    p.paragraph_format.space_after = Pt(8 if level == 1 else 4)
    p.paragraph_format.line_spacing = 1.2
    r = p.add_run(text.upper() if level == 1 else text)
    if level == 1:
        set_run_font(r, size_pt=14.0, bold=True, italic=False)
    elif level == 2:
        set_run_font(r, size_pt=13.0, bold=True, italic=False)
    else:
        set_run_font(r, size_pt=13.0, bold=True, italic=True)


def add_prose(
    doc: Document,
    text: str,
    bold_prefix: str = "",
    indent: bool = True,
    align_justify: bool = True,
) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.3
    p.paragraph_format.space_after = Pt(6)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY if align_justify else WD_ALIGN_PARAGRAPH.LEFT
    if indent:
        p.paragraph_format.first_line_indent = Cm(1.0)
    if bold_prefix:
        r_pre = p.add_run(bold_prefix)
        set_run_font(r_pre, size_pt=13.0, bold=True)
    if text:
        r = p.add_run(text)
        set_run_font(r, size_pt=13.0)


def add_bullet(
    doc: Document,
    text: str,
    bold_prefix: str = "",
    level_indent_cm: float = 0.8,
    align_justify: bool = True,
) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.3
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.left_indent = Cm(level_indent_cm + 0.5)
    p.paragraph_format.first_line_indent = Cm(-0.4)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY if align_justify else WD_ALIGN_PARAGRAPH.LEFT
    r_bul = p.add_run("-  ")
    set_run_font(r_bul, size_pt=13.0, bold=False)
    if bold_prefix:
        r_pre = p.add_run(bold_prefix)
        set_run_font(r_pre, size_pt=13.0, bold=True)
    if text:
        r = p.add_run(text)
        set_run_font(r, size_pt=13.0)


class ReportBuilder:
    def __init__(self) -> None:
        self.doc = Document()
        configure_styles(self.doc)
        self.figures: list[tuple[int, str]] = []
        self.tables: list[tuple[int, str]] = []
        self.toc_entries: list[tuple[int, str]] = []
        self.md_lines: list[str] = []

    def reg_toc(self, level: int, title: str) -> None:
        self.toc_entries.append((level, title))

    def add_table_styled(
        self,
        headers: list[str],
        rows: list[list[str]],
        caption: str | None = None,
        font_pt: float = 11.0,
        col_widths_cm: list[float] | None = None,
    ) -> None:
        table = self.doc.add_table(rows=1, cols=len(headers))
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        set_table_borders(table, color="000000", sz="4")

        hdr = table.rows[0]
        mark_header_row(hdr)
        for i, htxt in enumerate(headers):
            cell = hdr.cells[i]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_shading(cell, "EAEAEA")
            set_cell_margins(cell, 80, 80, 95, 95)
            if col_widths_cm and i < len(col_widths_cm):
                cell.width = Cm(col_widths_cm[i])
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.15
            r = p.add_run(htxt)
            set_run_font(r, size_pt=font_pt, bold=True)

        for row_data in rows:
            row = table.add_row()
            mark_cant_split(row)
            for i, val in enumerate(row_data):
                cell = row.cells[i]
                cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
                set_cell_shading(cell, "FFFFFF")
                set_cell_margins(cell, 70, 70, 95, 95)
                if col_widths_cm and i < len(col_widths_cm):
                    cell.width = Cm(col_widths_cm[i])
                p = cell.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.18
                is_bold = len(headers) == 2 and i == 0 and caption is None
                r = p.add_run(val)
                set_run_font(r, size_pt=font_pt, bold=is_bold)

        if caption:
            t_num = len(self.tables) + 1
            self.tables.append((t_num, caption))
            cap_p = self.doc.add_paragraph()
            cap_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            cap_p.paragraph_format.space_before = Pt(4)
            cap_p.paragraph_format.space_after = Pt(10)
            r_cap = cap_p.add_run(f"Bảng {t_num}. {caption}")
            set_run_font(r_cap, size_pt=12.0, italic=True)
        else:
            sp = self.doc.add_paragraph()
            sp.paragraph_format.space_after = Pt(4)

    def add_figure(self, img_path: Path, caption: str, width_cm: float = 15.2, rel_md_path: str = "") -> None:
        if not img_path.exists():
            raise FileNotFoundError(f"Missing image asset: {img_path}")
        f_num = len(self.figures) + 1
        self.figures.append((f_num, caption))

        p_img = self.doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.space_before = Pt(6)
        p_img.paragraph_format.space_after = Pt(3)
        p_img.paragraph_format.keep_with_next = True
        p_img.add_run().add_picture(str(img_path), width=Cm(width_cm))

        p_cap = self.doc.add_paragraph()
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap.paragraph_format.space_before = Pt(2)
        p_cap.paragraph_format.space_after = Pt(10)
        r_cap = p_cap.add_run(f"Hình {f_num}. {caption}")
        set_run_font(r_cap, size_pt=12.0, italic=True)

        if rel_md_path:
            self.md_lines.append(f"![Hình {f_num}. {caption}]({rel_md_path})\n")
            self.md_lines.append(f"*Hình {f_num}. {caption}*\n")

    def md_table(self, headers: list[str], rows: list[list[str]], caption: str | None = None) -> None:
        t_num = len(self.tables)
        esc_md = lambda s: str(s).replace("|", "\\|").replace("\n", "<br>")
        self.md_lines.append("| " + " | ".join(esc_md(h) for h in headers) + " |")
        self.md_lines.append("| " + " | ".join("---" for _ in headers) + " |")
        for r in rows:
            self.md_lines.append("| " + " | ".join(esc_md(c) for c in r) + " |")
        if caption:
            self.md_lines.append(f"\n*Bảng {t_num}. {caption}*\n")
        else:
            self.md_lines.append("")

    def add_3nf_table(self, item: dict) -> None:
        t_num = len(self.tables) + 1
        caption = item["title"]
        self.tables.append((t_num, caption))

        table = self.doc.add_table(rows=4, cols=2)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        set_table_borders(table, color="000000", sz="4")

        # Row 0: Merged title row
        r0 = table.rows[0]
        mark_header_row(r0)
        c0 = r0.cells[0].merge(r0.cells[1])
        set_cell_shading(c0, "EAEAEA")
        set_cell_margins(c0, 75, 75, 100, 100)
        p0 = c0.paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p0.paragraph_format.space_after = Pt(0)
        set_run_font(p0.add_run(item["title"]), size_pt=11.0, bold=True)

        # Row 1: Column headers
        r1 = table.rows[1]
        mark_cant_split(r1)
        for i, htxt in enumerate(("Quy tắc nghiệp vụ", "Phụ thuộc hàm")):
            c = r1.cells[i]
            set_cell_shading(c, "FFFFFF")
            set_cell_margins(c, 70, 70, 100, 100)
            c.width = Cm(8.0)
            p = c.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(0)
            set_run_font(p.add_run(htxt), size_pt=11.0, bold=True)

        # Row 2: Body
        r2 = table.rows[2]
        mark_cant_split(r2)
        c_left = r2.cells[0]
        c_left.width = Cm(8.2)
        set_cell_shading(c_left, "FFFFFF")
        set_cell_margins(c_left, 75, 75, 100, 100)
        p_l = c_left.paragraphs[0]
        p_l.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p_l.paragraph_format.space_after = Pt(2)
        p_l.paragraph_format.line_spacing = 1.15
        for idx, rule in enumerate(item["rules"]):
            if idx > 0:
                p_l = c_left.add_paragraph()
                p_l.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p_l.paragraph_format.space_after = Pt(2)
                p_l.paragraph_format.line_spacing = 1.15
            set_run_font(p_l.add_run(f"- {rule}"), size_pt=11.0)

        c_right = r2.cells[1]
        c_right.width = Cm(7.8)
        set_cell_shading(c_right, "FFFFFF")
        set_cell_margins(c_right, 75, 75, 100, 100)
        p_r = c_right.paragraphs[0]
        p_r.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p_r.paragraph_format.space_after = Pt(0)
        p_r.paragraph_format.line_spacing = 1.2
        set_run_font(p_r.add_run(item["fds"]), size_pt=11.0)

        # Row 3: Merged conclusion
        r3 = table.rows[3]
        mark_cant_split(r3)
        c_bot = r3.cells[0].merge(r3.cells[1])
        set_cell_shading(c_bot, "FFFFFF")
        set_cell_margins(c_bot, 75, 75, 100, 100)
        p_b = c_bot.paragraphs[0]
        p_b.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p_b.paragraph_format.space_after = Pt(0)
        tbl_short = item["title"].replace("Chuẩn hóa quan hệ ", "")
        set_run_font(
            p_b.add_run(f"Kết luận: Khóa chính là {item['pk']}. Quan hệ {tbl_short} đã ở dạng chuẩn 3NF."),
            size_pt=11.0,
            bold=True,
        )

        cap_p = self.doc.add_paragraph()
        cap_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap_p.paragraph_format.space_before = Pt(4)
        cap_p.paragraph_format.space_after = Pt(10)
        set_run_font(cap_p.add_run(f"Bảng {t_num}. {caption}"), size_pt=12.0, italic=True)

        # Mirror in Markdown
        self.md_lines.append(f"**Bảng {t_num}. {caption}**\n")
        self.md_lines.append("| Quy tắc nghiệp vụ | Phụ thuộc hàm |")
        self.md_lines.append("| --- | --- |")
        rules_md = "<br>".join(f"- {r}" for r in item["rules"])
        self.md_lines.append(f"| {rules_md} | `{item['fds']}` |")
        self.md_lines.append(f"\n> **Kết luận:** Khóa chính là `{item['pk']}`. Quan hệ `{tbl_short}` đã ở dạng chuẩn 3NF.\n")

    def build_cover_and_front_matter(self) -> tuple:
        doc = self.doc

        # ---- COVER PAGE ----
        p1 = doc.add_paragraph()
        p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p1.paragraph_format.space_after = Pt(4)
        p1.paragraph_format.line_spacing = 1.25
        set_run_font(p1.add_run(META["university"] + "\n"), size_pt=14.0, bold=True)
        set_run_font(p1.add_run(META["school"]), size_pt=14.0, bold=True)

        p_div = doc.add_paragraph()
        p_div.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_div.paragraph_format.space_before = Pt(6)
        p_div.paragraph_format.space_after = Pt(36)
        set_run_font(p_div.add_run("--- *** ---"), size_pt=12.0, bold=True)

        p_c = doc.add_paragraph()
        p_c.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_c.paragraph_format.space_after = Pt(16)
        set_run_font(p_c.add_run(META["course"]), size_pt=15.0, bold=True)

        p_t = doc.add_paragraph()
        p_t.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_t.paragraph_format.line_spacing = 1.35
        p_t.paragraph_format.space_after = Pt(42)
        set_run_font(p_t.add_run(META["topic"]), size_pt=14.0, bold=True)

        # Clean borderless cover metadata alignment table
        meta_tbl = doc.add_table(rows=4, cols=2)
        meta_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        meta_tbl.autofit = False
        set_table_borders(meta_tbl, none=True)
        meta_rows = [
            ("Mã lớp học phần:", META["class_code"]),
            ("Nhóm thực hiện:", META["group_name"]),
            ("Sinh viên thực hiện:", "\n".join(META["members"])),
            ("Giảng viên hướng dẫn:", META["instructor"]),
        ]
        for idx, (k, v) in enumerate(meta_rows):
            row = meta_tbl.rows[idx]
            mark_cant_split(row)
            c0, c1 = row.cells[0], row.cells[1]
            c0.width = Cm(5.2)
            c1.width = Cm(9.8)
            set_cell_shading(c0, "FFFFFF")
            set_cell_shading(c1, "FFFFFF")
            set_cell_margins(c0, 70, 70, 90, 90)
            set_cell_margins(c1, 70, 70, 90, 90)
            p0 = c0.paragraphs[0]
            p0.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p0.paragraph_format.space_after = Pt(0)
            p0.paragraph_format.line_spacing = 1.25
            set_run_font(p0.add_run(k), size_pt=13.0, bold=True)
            p1c = c1.paragraphs[0]
            p1c.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p1c.paragraph_format.space_after = Pt(0)
            p1c.paragraph_format.line_spacing = 1.25
            set_run_font(p1c.add_run(v), size_pt=13.0)

        p_sp = doc.add_paragraph("\n\n")
        p_sp.paragraph_format.space_after = Pt(24)
        p_dt = doc.add_paragraph()
        p_dt.alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_run_font(p_dt.add_run(META["date_place"]), size_pt=13.0, bold=True)
        doc.add_page_break()

        # Markdown Cover
        self.md_lines.extend([
            f"<div align=\"center\">\n\n**{META['university']}**  \n**{META['school']}**\n\n### {META['course']}\n\n## {META['topic']}\n\n</div>\n",
            f"- Mã lớp: {META['class_code']}",
            f"- Nhóm: {META['group_name']}",
            "- Sinh viên thực hiện:",
            *[f"  - {m}" for m in META["members"]],
            f"- Giảng viên hướng dẫn: {META['instructor']}",
            f"- Thời gian: {META['date_place']}\n\n---\n",
        ])

        # ---- MỤC LỤC, DANH MỤC HÌNH VẼ, DANH MỤC BẢNG BIỂU ----
        add_heading_hust(doc, "MỤC LỤC", level=1, centered=True)
        toc_marker = doc.add_paragraph()
        doc.add_page_break()

        add_heading_hust(doc, "DANH MỤC HÌNH VẼ", level=1, centered=True)
        fig_marker = doc.add_paragraph()
        doc.add_page_break()

        add_heading_hust(doc, "DANH MỤC BẢNG BIỂU", level=1, centered=True)
        tbl_marker = doc.add_paragraph()
        doc.add_page_break()

        return toc_marker, fig_marker, tbl_marker

    def populate_front_matter(self, toc_marker, fig_marker, tbl_marker) -> None:
        p_toc = toc_marker.insert_paragraph_before()
        r_begin = p_toc.add_run()
        fc_b = OxmlElement("w:fldChar")
        fc_b.set(qn("w:fldCharType"), "begin")
        r_begin._r.append(fc_b)
        instr = OxmlElement("w:instrText")
        instr.set(qn("xml:space"), "preserve")
        instr.text = ' TOC \\o "1-3" \\h \\z \\u '
        r_begin._r.append(instr)
        fc_s = OxmlElement("w:fldChar")
        fc_s.set(qn("w:fldCharType"), "separate")
        r_begin._r.append(fc_s)

        for lvl, title in self.toc_entries:
            pt = toc_marker.insert_paragraph_before()
            pt.paragraph_format.space_after = Pt(2)
            pt.paragraph_format.line_spacing = 1.2
            pt.paragraph_format.left_indent = Cm((lvl - 1) * 0.65)
            r = pt.add_run(title)
            set_run_font(r, size_pt=13.0 if lvl == 1 else (12.5 if lvl == 2 else 12.0), bold=(lvl == 1))

        p_end = toc_marker.insert_paragraph_before()
        fc_e = OxmlElement("w:fldChar")
        fc_e.set(qn("w:fldCharType"), "end")
        p_end.add_run()._r.append(fc_e)

        p_tip = toc_marker.insert_paragraph_before()
        p_tip.paragraph_format.space_before = Pt(6)
        set_run_font(
            p_tip.add_run("(Lưu ý: Khi mở tệp bằng Microsoft Word, nhấn chuột phải vào mục lục và chọn Update Field để cập nhật số trang.)"),
            size_pt=11.0,
            italic=True,
        )

        for fnum, cap in self.figures:
            pf = fig_marker.insert_paragraph_before()
            pf.paragraph_format.space_after = Pt(2.5)
            pf.paragraph_format.line_spacing = 1.2
            set_run_font(pf.add_run(f"Hình {fnum}. {cap}"), size_pt=12.0)

        for tnum, cap in self.tables:
            ptb = tbl_marker.insert_paragraph_before()
            ptb.paragraph_format.space_after = Pt(2.5)
            ptb.paragraph_format.line_spacing = 1.2
            set_run_font(ptb.add_run(f"Bảng {tnum}. {cap}"), size_pt=12.0)

        for m in (toc_marker, fig_marker, tbl_marker):
            m._element.getparent().remove(m._element)

    def h(self, level: int, text: str) -> None:
        add_heading_hust(self.doc, text, level=level)
        self.reg_toc(level, text)
        prefix = "#" * level
        self.md_lines.append(f"\n{prefix} {text}\n")

    def p(self, text: str, bold_prefix: str = "", indent: bool = True, align_justify: bool = True) -> None:
        add_prose(self.doc, text, bold_prefix=bold_prefix, indent=indent, align_justify=align_justify)
        if bold_prefix and text:
            self.md_lines.append(f"**{bold_prefix}**{text}\n")
        elif bold_prefix:
            self.md_lines.append(f"**{bold_prefix}**\n")
        else:
            self.md_lines.append(f"{text}\n")

    def b(self, item: str | tuple[str, str], bold_prefix: str = "", align_justify: bool = True) -> None:
        if isinstance(item, tuple):
            pre, body = item[0], item[1]
        else:
            pre, body = bold_prefix, item
        add_bullet(self.doc, body, bold_prefix=pre, align_justify=align_justify)
        if pre and body:
            self.md_lines.append(f"- **{pre}**{body}")
        elif pre:
            self.md_lines.append(f"- **{pre}**")
        else:
            self.md_lines.append(f"- {body}")

    def build_all(self) -> None:
        toc_m, fig_m, tbl_m = self.build_cover_and_front_matter()

        # ================= CHƯƠNG 1 =================
        self.h(1, CH1["title"])
        self.h(2, "1.1. Đặt vấn đề")
        for para in CH1["1.1"]:
            self.p(para)
        for item in CH1["1.1_bullets"]:
            self.b(item)
        self.md_lines.append("")

        self.h(2, "1.2. Lý do chọn đề tài")
        for item in CH1["1.2_bullets"]:
            self.b(item)
        self.md_lines.append("")

        self.h(2, "1.3. Mục tiêu của đề tài")
        for item in CH1["1.3_bullets"]:
            self.b(item)
        self.md_lines.append("")

        self.h(2, "1.4. Đối tượng và phạm vi nghiên cứu")
        self.p("Đối tượng nghiên cứu tập trung vào 5 nhóm nghiệp vụ chính tại một mạng lưới trạm đổi pin xe máy điện:", indent=True)
        for item in CH1["1.4_domain_bullets"]:
            self.b(item)
        self.md_lines.append("")
        self.p("Phạm vi nghiên cứu của đề tài được xác định theo 4 khía cạnh sau:", indent=True)
        for item in CH1["1.4_scope"]:
            self.b(item)
        self.md_lines.append("")

        self.h(2, "1.5. Đặc tả yêu cầu phần mềm")
        self.h(3, "1.5.1. Yêu cầu chức năng")
        for item in CH1["1.5.1"]:
            self.b(item)
        self.md_lines.append("")

        self.h(3, "1.5.2. Yêu cầu phi chức năng")
        for item in CH1["1.5.2"]:
            self.b(item)
        self.md_lines.append("")

        self.h(2, "1.6. Phương pháp nghiên cứu và công cụ sử dụng")
        self.h(3, "1.6.1. Phương pháp nghiên cứu")
        for item in CH1["1.6.1"]:
            self.b(item)
        self.md_lines.append("")

        self.h(3, "1.6.2. Công cụ sử dụng")
        for item in CH1["1.6.2"]:
            self.b(item)
        self.md_lines.append("")

        self.doc.add_page_break()

        # ================= CHƯƠNG 2 =================
        self.h(1, CH2["title"])
        self.h(2, "2.1. Khảo sát nghiệp vụ quản lý và đổi pin hiện tại")
        for item in CH2["2.1"]:
            self.b(item)
        self.md_lines.append("")

        self.h(2, "2.2. Các vấn đề của hệ thống hiện tại")
        for item in CH2["2.2_bullets"]:
            self.b(item)
        self.md_lines.append("")

        self.h(2, "2.3. Xác định yêu cầu hệ thống")
        self.h(3, "2.3.1. Yêu cầu chức năng")
        for item in CH2["2.3.1"]:
            self.b(item)
        self.md_lines.append("")

        self.h(3, "2.3.2. Yêu cầu phi chức năng")
        self.add_table_styled(
            CH2["2.3_table_headers"],
            CH2["2.3_table_rows"],
            caption="Yêu cầu phi chức năng của hệ thống SmartSwapEV-CSharp",
            font_pt=11.0,
            col_widths_cm=[4.5, 11.5],
        )
        self.md_table(CH2["2.3_table_headers"], CH2["2.3_table_rows"], caption="Yêu cầu phi chức năng của hệ thống SmartSwapEV-CSharp")

        self.doc.add_page_break()

        # ================= CHƯƠNG 3 =================
        self.h(1, CH3_INTRO["title"])
        self.h(2, "3.1. Tổng quan hệ thống đề xuất")
        self.p(CH3_INTRO["3.1_intro"])
        for item in CH3_INTRO["3.1_pillars"]:
            self.b(item)
        self.md_lines.append("")

        self.h(2, "3.2. Biểu đồ Use Case")
        for grp in CH3_INTRO["uc_groups"]:
            self.h(3, grp["sec"])
            self.add_figure(
                DIAG_DIR / grp["fig_file"],
                grp["fig_cap"],
                width_cm=15.0,
                rel_md_path=f"report_assets/diagrams/{grp['fig_file']}",
            )
            if grp["fig_file"] in MERMAID_BLOCKS:
                self.md_lines.append(MERMAID_BLOCKS[grp["fig_file"]] + "\n")
            headers = ["Tên chức năng (Use Case)", "Tác nhân (Actor)"]
            self.add_table_styled(headers, grp["rows"], caption=grp["tbl_cap"], font_pt=11.0, col_widths_cm=[10.0, 6.0])
            self.md_table(headers, grp["rows"], caption=grp["tbl_cap"])

        self.h(2, "3.3. Đặc tả Use Case")
        for uc in USE_CASES:
            self.h(3, uc["sec"])
            self.p("", bold_prefix="Phần đầu:", indent=False, align_justify=False)
            self.b(uc["name"], "Tên chức năng: ", align_justify=False)
            self.b(uc["pre"], "Tiền điều kiện: ", align_justify=False)
            self.b(uc["post"], "Hậu điều kiện: ", align_justify=False)
            self.b("", "Dữ liệu vào:", align_justify=False)
            for inp in uc["inputs"]:
                add_bullet(self.doc, inp, level_indent_cm=1.5, align_justify=False)
                self.md_lines.append(f"  - {inp}")
            self.b("", "Dữ liệu ra:", align_justify=False)
            add_bullet(self.doc, uc["out_ok"], bold_prefix="Thành công: ", level_indent_cm=1.5, align_justify=False)
            add_bullet(self.doc, uc["out_err"], bold_prefix="Lỗi: ", level_indent_cm=1.5, align_justify=False)
            self.md_lines.append(f"  - **Thành công:** {uc['out_ok']}")
            self.md_lines.append(f"  - **Lỗi:** {uc['out_err']}\n")

            self.p("Bảng quyết định:", bold_prefix="Phần thân - ", indent=False, align_justify=False)
            dec_headers = ["Điều kiện", "Hành động"]
            self.add_table_styled(dec_headers, uc["rows"], caption=None, font_pt=11.0, col_widths_cm=[7.5, 8.5])
            self.md_table(dec_headers, uc["rows"], caption=None)

        self.h(2, "3.4. Biểu đồ Activity")
        self.p("Các biểu đồ Activity dưới đây mô tả trình tự xử lý, các nhánh điều kiện và ngoại lệ của 6 quy trình nghiệp vụ chính trong hệ thống:")
        for sec, desc, fname, cap in CH3_INTRO["activities"]:
            self.h(3, sec)
            self.p(desc)
            self.add_figure(DIAG_DIR / fname, cap, width_cm=15.2, rel_md_path=f"report_assets/diagrams/{fname}")
            if fname in MERMAID_BLOCKS:
                self.md_lines.append(MERMAID_BLOCKS[fname] + "\n")

        self.h(2, "3.5. Biểu đồ Sequence")
        self.p("Các biểu đồ Sequence minh họa trình tự trao đổi thông điệp giữa giao diện người dùng hoặc tủ phần cứng, tầng tiếp nhận API, các dịch vụ nghiệp vụ và tầng truy xuất dữ liệu:")
        for sec, desc, fname, cap in CH3_INTRO["sequences"]:
            self.h(3, sec)
            self.p(desc)
            self.add_figure(DIAG_DIR / fname, cap, width_cm=15.2, rel_md_path=f"report_assets/diagrams/{fname}")
            if fname in MERMAID_BLOCKS:
                self.md_lines.append(MERMAID_BLOCKS[fname] + "\n")

        self.h(2, "3.6. Biểu đồ Class")
        for sec, desc, fname, cap in CH3_INTRO["classes"]:
            self.h(3, sec)
            self.p(desc)
            self.add_figure(DIAG_DIR / fname, cap, width_cm=15.2, rel_md_path=f"report_assets/diagrams/{fname}")
            if fname in MERMAID_BLOCKS:
                self.md_lines.append(MERMAID_BLOCKS[fname] + "\n")

        self.doc.add_page_break()

        # ================= CHƯƠNG 4 =================
        self.h(1, CH4_INTRO["title"])
        self.h(2, "4.1. Mô hình dữ liệu (ERD - Entity Relationship Diagram)")
        self.h(3, "4.1.1. Các thực thể chính")
        for item in CH4_INTRO["4.1.1_entities"]:
            self.b(item)
        self.md_lines.append("")

        self.h(3, "4.1.2. Sơ đồ thực thể liên kết")
        self.add_figure(
            DIAG_DIR / "fig21_erd_full.png",
            "Sơ đồ thực thể liên kết (ERD) đầy đủ 18 bảng của hệ thống SmartSwapEV",
            width_cm=15.5,
            rel_md_path="report_assets/diagrams/fig21_erd_full.png",
        )
        self.md_lines.append(MERMAID_BLOCKS["fig21_erd_full.png"] + "\n")

        self.h(3, "4.1.3. Mô tả các mối quan hệ quan trọng")
        for idx, item in enumerate(CH4_INTRO["4.1.3_relationships"], start=1):
            if ":" in item:
                pre, body = item.split(":", 1)
                self.p(body, bold_prefix=f"{idx}. {pre}:", indent=False)
            else:
                self.p(f"{idx}. {item}", indent=False)

        self.h(2, "4.2. Thiết kế các bảng dữ liệu")
        self.h(3, "4.2.1. Chuyển mô hình thực thể liên kết sang mô hình quan hệ")
        self.p("Từ sơ đồ thực thể liên kết ở mục 4.1, hệ thống cơ sở dữ liệu trên SQLite được ánh xạ thành 18 bảng quan hệ như trình bày tại Bảng 7:")

        # Bảng 7: 3-column grid (6 rows x 3 cols = 18 relations)
        t7_num = len(self.tables) + 1
        t7_cap = "Chuyển mô hình thực thể liên kết sang mô hình quan hệ (18 bảng)"
        self.tables.append((t7_num, t7_cap))
        grid_tbl = self.doc.add_table(rows=6, cols=3)
        grid_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        grid_tbl.autofit = False
        set_table_borders(grid_tbl, color="000000", sz="4")
        for idx, (rel_name, attrs) in enumerate(RELATIONAL_GRID_CELLS):
            r_i, c_i = divmod(idx, 3)
            row = grid_tbl.rows[r_i]
            mark_cant_split(row)
            cell = row.cells[c_i]
            cell.width = Cm(5.33)
            set_cell_shading(cell, "FFFFFF")
            set_cell_margins(cell, 70, 70, 85, 85)
            p0 = cell.paragraphs[0]
            p0.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p0.paragraph_format.space_after = Pt(2)
            set_run_font(p0.add_run(f"{idx+1}. {rel_name}:"), size_pt=10.5, bold=True)
            for attr in attrs:
                pa = cell.add_paragraph()
                pa.alignment = WD_ALIGN_PARAGRAPH.LEFT
                pa.paragraph_format.space_after = Pt(0)
                pa.paragraph_format.line_spacing = 1.12
                set_run_font(pa.add_run(f"- {attr}"), size_pt=10.0)
        p7c = self.doc.add_paragraph()
        p7c.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p7c.paragraph_format.space_before = Pt(4)
        p7c.paragraph_format.space_after = Pt(10)
        set_run_font(p7c.add_run(f"Bảng {t7_num}. {t7_cap}"), size_pt=12.0, italic=True)

        self.md_lines.append(f"**Bảng {t7_num}. {t7_cap}**\n")
        self.md_lines.append("| Nhóm 1 | Nhóm 2 | Nhóm 3 |")
        self.md_lines.append("| --- | --- | --- |")
        for r_i in range(6):
            cells_md = []
            for c_i in range(3):
                rn, ats = RELATIONAL_GRID_CELLS[r_i * 3 + c_i]
                cells_md.append(f"**{r_i*3+c_i+1}. {rn}:**<br>" + "<br>".join(f"- {a}" for a in ats))
            self.md_lines.append("| " + " | ".join(cells_md) + " |")
        self.md_lines.append("")

        self.h(3, "4.2.2. Chuẩn hóa dữ liệu về dạng chuẩn 3NF")
        self.p("Tất cả 18 bảng đều được kiểm tra phụ thuộc hàm để loại bỏ phụ thuộc bộ phận và phụ thuộc bắc cầu, đảm bảo đạt dạng chuẩn 3NF (Bảng 8 đến Bảng 25):")
        for item in THREE_NF_TABLES:
            self.add_3nf_table(item)

        self.h(2, "4.3. Từ điển dữ liệu")
        self.p("Phần từ điển dữ liệu dưới đây trình bày kiểu dữ liệu, miền giá trị, giá trị mẫu và ràng buộc toàn vẹn của toàn bộ 18 bảng trong hệ thống:")
        dd_headers = ["Tên thuộc tính", "Kiểu dữ liệu", "Chiều dài / Miền", "Giá trị mẫu", "Mô tả", "Ghi chú"]
        for tbl_label, dd_rows in DATA_DICTIONARY:
            self.h(3, tbl_label)
            self.add_table_styled(dd_headers, dd_rows, caption=None, font_pt=10.5, col_widths_cm=[2.7, 1.7, 2.2, 2.7, 4.1, 2.6])
            self.md_table(dd_headers, dd_rows, caption=None)

        self.doc.add_page_break()

        # ================= CHƯƠNG 5 =================
        self.h(1, CH5["title"])
        self.h(2, "5.1. Kiến trúc hệ thống (Mô hình IoT 3 tầng)")
        self.p(CH5["5.1_intro"])
        self.add_figure(
            DIAG_DIR / "fig22_arch_3tier.png",
            "Kiến trúc tổng thể hệ thống IoT 3 tầng SmartSwapEV (C# .NET 10 + ESP32 Wokwi)",
            width_cm=15.2,
            rel_md_path="report_assets/diagrams/fig22_arch_3tier.png",
        )
        self.md_lines.append(MERMAID_BLOCKS["fig22_arch_3tier.png"] + "\n")
        for item in CH5["5.1_tiers"]:
            self.b(item)
        self.md_lines.append("")

        self.p("Bảng 26 dưới đây tổng hợp sơ đồ nối chân phần cứng trên mạch ESP32 DevKitC V4 dùng cho mô hình tủ đổi pin:", indent=True)
        self.add_table_styled(
            CH5["esp32_pin_headers"],
            CH5["esp32_pin_rows"],
            caption="Sơ đồ kết nối GPIO phần cứng ESP32 DevKitC V4 (Tủ đổi pin 6 ngăn)",
            font_pt=11.0,
            col_widths_cm=[3.2, 4.0, 2.8, 6.0],
        )
        self.md_table(CH5["esp32_pin_headers"], CH5["esp32_pin_rows"], caption="Sơ đồ kết nối GPIO phần cứng ESP32 DevKitC V4 (Tủ đổi pin 6 ngăn)")

        self.h(2, "5.2. Thiết kế giao diện")
        for item in CH5["5.2"]:
            self.b(item)
        self.md_lines.append("")

        self.h(2, "5.3. Công nghệ sử dụng")
        for item in CH5["5.3"]:
            self.b(item)
        self.md_lines.append("")

        self.h(2, "5.4. Kết quả chạy thử và Kiểm thử")
        self.p(CH5["5.4_test_intro"])
        self.add_table_styled(
            CH5["test_headers"],
            CH5["test_rows"],
            caption="Kết quả thực thi bộ kiểm thử tự động xUnit trên SmartSwapEV-CSharp (10/10 Passed)",
            font_pt=10.5,
            col_widths_cm=[1.0, 5.2, 5.8, 1.8, 2.2],
        )
        self.md_table(CH5["test_headers"], CH5["test_rows"], caption="Kết quả thực thi bộ kiểm thử tự động xUnit trên SmartSwapEV-CSharp (10/10 Passed)")

        self.p(
            f"Dưới đây là {len(CH5['screenshots'])} ảnh chụp giao diện thực tế khi chạy chương trình ở trạng thái hoạt động bình thường cho cả người dùng khách hàng và quản trị viên:"
        )
        for fname, cap, intro_desc in CH5["screenshots"]:
            self.p(intro_desc)
            w_cm = 7.2 if "mobile" in fname else 15.2
            self.add_figure(SHOT_DIR / fname, cap, width_cm=w_cm, rel_md_path=f"report_assets/screenshots/{fname}")

        self.doc.add_page_break()

        # ================= CHƯƠNG 6 =================
        self.h(1, CH6["title"])
        self.h(2, "6.1. Kết quả đạt được")
        self.p("", bold_prefix="Về mặt kỹ thuật:", indent=False, align_justify=False)
        for item in CH6["6.1_tech"]:
            self.b(item)
        self.md_lines.append("")
        self.p("", bold_prefix="Về mặt chức năng:", indent=False, align_justify=False)
        for item in CH6["6.1_func"]:
            self.b(item)
        self.md_lines.append("")

        self.h(2, "6.2. Hạn chế của đề tài")
        for item in CH6["6.2"]:
            self.b(item)
        self.md_lines.append("")

        self.h(2, "6.3. Hướng phát triển")
        for item in CH6["6.3"]:
            self.b(item)
        self.md_lines.append("")

        self.doc.add_page_break()

        # ================= KẾT LUẬN =================
        self.h(1, "KẾT LUẬN")
        for para in CH6["conclusion"]:
            self.p(para)

        self.populate_front_matter(toc_m, fig_m, tbl_m)
        OUT_DOCX.parent.mkdir(parents=True, exist_ok=True)
        self.doc.save(OUT_DOCX)

        md_front = [
            "## MỤC LỤC\n",
            *[f"{'  '*(lvl-1)}- {title}" for lvl, title in self.toc_entries],
            "\n## DANH MỤC HÌNH VẼ\n",
            *[f"- Hình {fnum}. {cap}" for fnum, cap in self.figures],
            "\n## DANH MỤC BẢNG BIỂU\n",
            *[f"- Bảng {tnum}. {cap}" for tnum, cap in self.tables],
            "\n---\n",
        ]
        cover_end_idx = next(i for i, ln in enumerate(self.md_lines) if ln.endswith("---\n")) + 1
        final_md = "\n".join(self.md_lines[:cover_end_idx] + md_front + self.md_lines[cover_end_idx:])
        OUT_MD.write_text(final_md, encoding="utf-8")

        print(f"Successfully built DOCX: {OUT_DOCX} ({OUT_DOCX.stat().st_size:,} bytes)")
        print(f"Successfully built MD:   {OUT_MD} ({OUT_MD.stat().st_size:,} bytes)")
        print(f"Totals: {len(self.figures)} figures, {len(self.tables)} numbered tables, {len(self.toc_entries)} TOC entries.")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--out":
        OUT_DOCX = Path(sys.argv[2])
    ReportBuilder().build_all()
