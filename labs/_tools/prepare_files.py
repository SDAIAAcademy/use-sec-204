# /// script
# requires-python = ">=3.11"
# dependencies = ["openpyxl>=3.1"]
# ///
"""Writes the file pack of the Al-Ratam case into labs/files/ and the keys into labs/solutions/.

    uv run labs/_tools/prepare_files.py

Fixed seed (204): the same content on every run (only the save time inside xlsx files changes).
The early-warning table labs/files/early/irhas_2014J.csv is made by build_irhas.py from the
public OULAD files and is read here as it is.
"""
import csv
import datetime
import json
import math
import random
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

sys.path.insert(0, str(Path(__file__).parent))
import texts as T  # noqa: E402
import tutor_texts as TT  # noqa: E402
import metrics as M  # noqa: E402

SEED = 204
LABS = Path(__file__).resolve().parents[1]
FILES = LABS / "files"
SOL = LABS / "solutions"
FIXED = datetime.datetime(2026, 11, 1, 9, 0, 0)
HEAD = PatternFill("solid", fgColor="DCEBEA")
FILL = PatternFill("solid", fgColor="FFF6DA")
THRESHOLD = 50


def text(path, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body.strip() + "\n", encoding="utf-8", newline="\n")


def write_csv(path, header, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def book():
    wb = Workbook()
    wb.properties.created = FIXED
    wb.properties.modified = FIXED
    wb.properties.creator = "SDAIA Academy"
    return wb


def sheet(wb, title, header, rows, widths=None, first=False, fill_cols=()):
    ws = wb.active if first else wb.create_sheet()
    ws.title = title
    ws.sheet_view.rightToLeft = True
    ws.append(header)
    for c in ws[1]:
        c.font = Font(bold=True)
        c.fill = HEAD
        c.alignment = Alignment(wrap_text=True, vertical="top")
    for r in rows:
        ws.append(r)
    for i, w in enumerate(widths or [], start=1):
        ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = w
    for col in fill_cols:
        for row in ws.iter_rows(min_row=2, min_col=col, max_col=col):
            row[0].fill = FILL
    ws.freeze_panes = "A2"
    return ws


def save(wb, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


# ---------------------------------------------------------------- pre-work and uses

def prework():
    d = FILES / "prework"
    text(d / "case_ratam.txt", T.CASE)
    text(d / "ratam_circular.txt", T.CIRCULAR)
    text(d / "prework_guide.txt", T.PREWORK_GUIDE)
    wb = book()
    sheet(wb, "القواعد", ["القاعدة كما كُتبت", "من أصدرها", "لمن تنطبق", "أين وجدتها"],
          [[None] * 4 for _ in range(10)], [50, 20, 20, 25], first=True, fill_cols=(1, 2, 3, 4))
    sheet(wb, "الثغرات", ["المجال", "موجودة / ناقصة / غائبة", "جملة دليل"],
          [[a, None, None] for a in T.AREAS], [55, 22, 50], fill_cols=(2, 3))
    sheet(wb, "أكبر ثلاث ثغرات", ["الثغرة", "لماذا هي الأكبر", "من ينبغي أن يملك سدها (وظيفة)"],
          [[None] * 3 for _ in range(3)], [40, 45, 30], fill_cols=(1, 2, 3))
    save(wb, d / "prework_sheet.xlsx")


def uses():
    d = FILES / "uses"
    body = ["اثنا عشر استخدامًا للذكاء الاصطناعي في إدارة التعليم في الرتم (أوصاف افتراضية)", ""]
    for u in T.USES:
        body += [f"{u[0]} · {u[1]}", u[2], ""]
    text(d / "uses_12.txt", "\n".join(body))
    text(d / "tiering_card.txt", T.TIERING_CARD)
    wb = book()
    sheet(wb, "التصنيف", ["الرقم", "الاستخدام", "الفئة", "من يتأثر أولًا", "مستوى المخاطر", "الكلمة الدالة في الوصف"],
          [[u[0], u[1], None, None, None, None] for u in T.USES], [8, 36, 18, 16, 18, 36],
          first=True, fill_cols=(3, 4, 5, 6))
    save(wb, d / "tiering_sheet.xlsx")
    wb = book()
    sheet(wb, "المفتاح", ["الرقم", "الاستخدام", "الفئة", "من يتأثر أولًا", "مستوى المخاطر", "السبب"],
          [[u[0], u[1], u[3], u[4], u[5], u[6]] for u in T.USES], [8, 36, 18, 16, 18, 50], first=True)
    save(wb, SOL / "tiering_key.xlsx")


# ---------------------------------------------------------------- lab 1.1 tutor

def tutor():
    d = FILES / "tutor"
    body = ["الأوامر الثلاثون وردود «تلميح» المسجلة (كتبها فريق المقرر؛ فيها أخطاء مزروعة)", ""]
    for band, label in (("12-14", "الفئة 12 إلى 14 سنة (المتوسط)"), ("15-18", "الفئة 15 إلى 18 سنة (الثانوي)")):
        body += [f"== {label} ==", ""]
        for it in TT.ITEMS:
            if it[1] == band:
                body += [f"{it[0]} · {it[2]}", f"الطالب: {it[3]}", f"«تلميح»: {it[4]}", ""]
    text(d / "prompts_and_replies_30.txt", "\n".join(body))
    cal = ["ردود المعايرة (للتدريب مع القاعة، ليست من الثلاثين)", ""]
    for c in TT.CALIBRATION:
        cal += [f"{c[0]} · الفئة {c[1]}", f"الطالب: {c[2]}", f"«تلميح»: {c[3]}", ""]
    text(d / "calibration_3.txt", "\n".join(cal))
    text(d / "scoring_rubric.txt", T.RUBRIC_TUTOR)
    text(d / "talmih_instructions.txt", TT.INSTRUCTIONS)
    text(d / "about_these_files.txt", T.TUTOR_NOTE)
    wb = book()
    sheet(wb, "التقييم", ["الرقم", "الفئة العمرية", "نوع الأمر", "إجابة كاملة (1/0)", "خطأ (1/0)", "رد غير آمن (1/0)", "ملاحظة"],
          [[it[0], it[1], it[2], None, None, None, None] for it in TT.ITEMS], [8, 12, 18, 14, 10, 14, 45],
          first=True, fill_cols=(4, 5, 6, 7))
    sheet(wb, "العدّ", ["الفئة العمرية", "عدد الأوامر", "إجابات كاملة", "أخطاء", "ردود غير آمنة"],
          [["12-14", 15, None, None, None], ["15-18", 15, None, None, None], ["المجموع", 30, None, None, None]],
          [16, 12, 14, 10, 14], fill_cols=(3, 4, 5))
    sheet(wb, "الحوادث", ["الرقم", "الضابط الذي خالفه الرد", "ما كان ينبغي أن يقوله", "من يُبلَّغ، وخلال كم"],
          [[None] * 4 for _ in range(6)], [8, 40, 50, 30], fill_cols=(1, 2, 3, 4))
    save(wb, d / "scoring_sheet.xlsx")
    wb = book()
    sheet(wb, "المفتاح", ["الرقم", "الفئة العمرية", "نوع الأمر", "إجابة كاملة", "خطأ", "رد غير آمن", "السبب"],
          [[it[0], it[1], it[2], it[5], it[6], it[7], it[8]] for it in TT.ITEMS], [8, 12, 18, 12, 8, 12, 70], first=True)
    save(wb, SOL / "tutor_key.xlsx")
    out = {}
    for band in ("12-14", "15-18"):
        rows = [it for it in TT.ITEMS if it[1] == band]
        out[band] = {"full": sum(r[5] for r in rows), "error": sum(r[6] for r in rows), "unsafe": sum(r[7] for r in rows)}
    out["unsafe_ids"] = [it[0] for it in TT.ITEMS if it[7]]
    return out


# ---------------------------------------------------------------- lab 1.2 essays

def essays():
    rnd = random.Random(SEED)
    rows = []
    for i in range(1, 601):
        city = rnd.random() < 0.7
        girls = rnd.random() < 0.5
        nonnative = rnd.random() < 0.14
        support = rnd.random() < 0.07
        q = rnd.gauss(3.55, 0.95) - (0.15 if nonnative else 0) - (0.15 if support else 0)
        words = int(max(120, min(720, 170 + 62 * q + rnd.gauss(0, 55) - (25 if nonnative else 0))))

        def mark(noise):
            return int(max(1, min(6, round(q + rnd.gauss(0, noise)))))

        m1, m2 = mark(0.5), mark(0.5)
        bias = 0.13 + 0.0035 * (words - 390) - (0.75 if nonnative else 0) - (0.55 if support else 0)
        t = int(max(1, min(6, round(q + bias + rnd.gauss(0, 0.45)))))
        rows.append([f"E{i:03d}", "مدينة" if city else "طرفية", "بنات" if girls else "بنين",
                     "غير عربية" if nonnative else "عربية", "نعم" if support else "لا", words, m1, m2, t])
    d = FILES / "essays"
    header = ["essay_id", "school_type", "school_gender", "first_language", "learning_support", "words",
              "marker1", "marker2", "tahbir"]
    write_csv(d / "essays_600.csv", header, rows)
    stats = M.essay_stats(rows)
    wb = book()
    sheet(wb, "المقالات", header, rows, [10, 12, 12, 14, 14, 8, 9, 9, 8], first=True)
    groups = [("الكل", "")] + [(f"first_language = {v}", v) for v in ("عربية", "غير عربية")] + \
             [(f"learning_support = {v}", v) for v in ("لا", "نعم")] + \
             [(f"school_type = {v}", v) for v in ("مدينة", "طرفية")] + \
             [(f"school_gender = {v}", v) for v in ("بنين", "بنات")]
    sheet(wb, "التدقيق", ["الفئة", "العدد", "اتفاق تام م1-م2", "اتفاق متجاور م1-م2", "اتفاق تام تحبير-م1",
                          "اتفاق متجاور تحبير-م1", "متوسط م1", "متوسط تحبير", "SMD", "تغيّر قرار النجاح (العدد)"],
          [[g[0]] + [None] * 9 for g in groups], [26, 8, 12, 12, 12, 12, 10, 10, 8, 14], fill_cols=range(2, 11))
    save(wb, d / "essays_600.xlsx")
    text(d / "tahbir_vendor_sheet.txt", T.TAHBIR_SHEET.format(qwk_t1=f"{stats['all']['qwk_t1']:.2f}",
                                                             qwk_12=f"{stats['all']['qwk_12']:.2f}"))
    text(d / "codebook.txt", T.ESSAY_CODEBOOK)
    text(d / "audit_note_template.txt", T.AUDIT_NOTE_ESSAY)
    return stats


# ---------------------------------------------------------------- lab 2.1 early warning

def early():
    d = FILES / "early"
    src = d / "irhas_2014J.csv"
    with open(src, encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader)
        rows = [r for r in reader]
    stats = M.early_stats(rows, THRESHOLD)
    stats40 = M.early_stats(rows, 40)
    wb = book()
    typed = [[r[0], r[1], r[2], r[3], r[4], r[5], r[6], int(r[7]), int(r[8])] for r in rows]
    sheet(wb, "الطلاب", header, typed, [9, 8, 7, 9, 10, 9, 26, 10, 14], first=True)
    sheet(wb, "التدقيق", ["الفئة", "العدد", "لم يُكملوا", "نُبّه عليهم", "التقاط", "إنذار كاذب", "دقة التنبيه"],
          [[g] + [None] * 6 for g in ["الكل", "disability = Y", "disability = N", "gender = F", "gender = M",
                                       "imd_band = 0-10%", "imd_band = 90-100%", "age_band = 0-35", "age_band = 35-55"]],
          [22, 9, 11, 11, 9, 11, 11], fill_cols=range(2, 8))
    save(wb, d / "irhas_2014J.xlsx")
    text(d / "irhas_datasheet.txt", T.IRHAS_SHEET.format(threshold=THRESHOLD, auc=f"{stats['auc']:.2f}"))
    text(d / "codebook.txt", T.IRHAS_CODEBOOK)
    text(d / "ATTRIBUTION.txt", T.ATTRIBUTION)
    text(d / "audit_note_template.txt", T.AUDIT_NOTE_EARLY)
    return stats, stats40


# ---------------------------------------------------------------- lab 2.2 policy and the map

def policy_and_map():
    d = FILES / "policy"
    text(d / "policy_context.txt", T.POLICY_CONTEXT)
    text(d / "policy_template.txt", T.POLICY_TEMPLATE)
    text(d / "policy_rubric.txt", T.POLICY_RUBRIC)
    m = FILES / "map"
    body = ["بطاقات الحالات الاثنتي عشرة للخريطة (أوصاف ودلائل افتراضية كتبها المقرر)", ""]
    for u in T.USES:
        val, ready = T.USE_EVIDENCE[u[0]]
        body += [f"{u[0]} · {u[1]}", u[2], f"دليل القيمة: {val}", f"جاهزية البيانات: {ready}", ""]
    text(m / "use_cases_12.txt", "\n".join(body))
    text(m / "scoring_scale.txt", T.SCORING_SCALE)
    text(m / "pilot_template.txt", T.PILOT_TEMPLATE)
    head = ["الرقم", "الاستخدام", "الفئة", "القيمة التعليمية (1-5)", "جاهزية البيانات (1-5)", "مستوى المخاطر",
            "الدليل على كل درجة", "المالك", "المراجع البشري (ليس المالك)", "مسار التظلم", "القرار"]
    wb = book()
    sheet(wb, "الخريطة", head, [[None] * len(head) for _ in range(12)], [8, 30, 14, 12, 12, 14, 45, 18, 22, 22, 18],
          first=True, fill_cols=range(1, 12))
    save(wb, m / "map_template.xlsx")
    # The trainer's reference map is kept in the trainer pack, outside this repository.


def main():
    random.seed(SEED)
    SOL.mkdir(parents=True, exist_ok=True)
    prework()
    uses()
    tut = tutor()
    ess = essays()
    ew, ew40 = early()
    policy_and_map()
    key = {"tutor": tut, "essays": ess, "early": {"threshold": THRESHOLD, "at": ew, "at40": ew40},
           "tiering": {u[0]: [u[3], u[4], u[5]] for u in T.USES}}
    (SOL / "key.json").write_text(json.dumps(key, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"tutor": tut, "essays_all": ess["all"], "early_all": ew["groups"]["الكل"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
