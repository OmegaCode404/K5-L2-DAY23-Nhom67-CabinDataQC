"""kiem_cabin.py — script QC lô cabin, Day 23 · GĐ2 (bản học viên).

Chạy:   python src/kiem_cabin.py lo/CAB-B01 --out report.csv
Chấm thử trên lô luyện:  python src/kiem_cabin.py luyen/CAB-L01 --out r.csv
                         python src/cham_report.py r.csv luyen/dap_an_CAB-L01.csv

Mỗi dòng report là MỘT CÂU HỎI cho người kiểm, chưa phải kết luận (Day 21).
Cột report: phan, doi_tuong, vi_tri, quy_tac, muc, bai, chi_tiet
  phan      : hoso | dms | oms
  doi_tuong : hoso -> tên file / consent_id / person_id / "ma_tran"
              dms  -> mã clip        oms -> image_id
  vi_tri    : dms  -> "start-end" (frame, tính cả hai đầu), để trống nếu cấp clip
              oms  -> "ann=<id>[;<id>...]"
              hoso -> tên cột liên quan: file | ghi_chu | consent_id | split; ô ma trận: "<phu_kien>|<light>"
  muc       : cao | tb | thap

Đã có sẵn (lấy từ script trong video Day 21, 22, 23):
  hoso_danh_tinh_co_ban, hoso_thieu_phieu_co_ban, dms_bang_su_kien, oms_bai1_co_ban
Phần TODO-1 … TODO-7 là phần bắt buộc của Lab. Phần TUỲ CHỌN (+) có điểm cộng.
Được nhờ trợ lý AI viết code, nhưng: quy tắc lấy từ guideline, không để AI đoán;
chạy thử trên dòng sai cố ý và dòng đúng trước khi tin; không dán ảnh mặt vào AI.
"""
import argparse, csv, json, math, os, re, statistics
from collections import Counter, defaultdict
from PIL import Image, ImageDraw
import numpy as np

from cabin_chuan import (GIA_TRI, SU_KIEN, SO_FRAME_TOI_THIEU, SKELETON, EAR_DIEM, GHE,
                         THUOC_TINH_PERSON, CAP_POSE, MOC_DAU, NGUONG_POSE_VISIBLE,
                         doc_csv, ear_mat, mar, runs, doc_coco)

FLAGS = []
def flag(phan, doi_tuong, vi_tri, quy_tac, muc, bai, chi_tiet):
    FLAGS.append(dict(phan=phan, doi_tuong=str(doi_tuong), vi_tri=vi_tri, quy_tac=quy_tac,
                      muc=muc, bai=bai, chi_tiet=chi_tiet))

def gop_frame(frames, gap=1):
    """[3,4,5,9,10] -> [[3,5],[9,10]]: gộp frame liền nhau để báo theo đoạn."""
    out = []
    for f in sorted(set(frames)):
        if out and f - out[-1][1] <= gap: out[-1][1] = f
        else: out.append([f, f])
    return out

# =====================================================================
# Nạp lô — đã viết sẵn, không cần sửa
# =====================================================================
def nap_lo(lo):
    L = {}
    hd, dd, od = (os.path.join(lo, x) for x in ("hoso", "dms", "oms"))
    L["manifest"] = doc_csv(os.path.join(hd, "manifest.csv"))
    L["nguoi"] = {r["person_id"]: r for r in doc_csv(os.path.join(hd, "nguoi_tham_gia.csv"))}
    L["phieu"] = {r["consent_id"]: r for r in doc_csv(os.path.join(hd, "phieu_dong_y.csv"))}
    L["chia_tap"] = {r["file"]: r["split"] for r in doc_csv(os.path.join(hd, "chia_tap.csv"))}
    L["kich_ban"] = {r["scenario"]: r for r in doc_csv(os.path.join(hd, "kich_ban.csv"))}
    L["muc_tieu"] = json.load(open(os.path.join(hd, "muc_tieu.json"), encoding="utf-8"))
    # DMS
    L["frames"] = defaultdict(list)                    # clip -> list dòng frames.csv (đã sắp theo frame)
    for r in doc_csv(os.path.join(dd, "frames.csv")):
        L["frames"][r["clip"]].append(r)
    for c in L["frames"]:
        L["frames"][c].sort(key=lambda r: int(r["frame"]))
    L["events"] = defaultdict(list)                    # clip -> list dòng events.csv
    for r in doc_csv(os.path.join(dd, "events.csv")):
        L["events"][r["clip"]].append(r)
    L["diem"] = defaultdict(list)                      # (clip, frame) -> list dòng face_points.csv
    with open(os.path.join(dd, "face_points.csv"), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            L["diem"][(r["clip"], int(r["frame"]))].append(r)
    # OMS
    L["coco"], L["ten_lop"] = doc_coco(os.path.join(od, "instances_default.json"))
    L["anh"] = defaultdict(list)                       # image_id -> list annotation
    for a in L["coco"]["annotations"]:
        L["anh"][a["image_id"]].append(a)
    L["pose"] = defaultdict(dict)                      # person_ann_id -> {point: dòng pose_points.csv}
    for r in doc_csv(os.path.join(od, "pose_points.csv")):
        L["pose"][int(r["person_ann_id"])][int(r["point"])] = r
    L["vung_ghe"] = json.load(open(os.path.join(od, "so_do_ghe.json"), encoding="utf-8"))["vung"]
    return L

def diem_dung_duoc(L, clip, frame):
    """dict point_id -> (x, y) cho các điểm có toạ độ và không Outside."""
    return {int(p["point_id"]): (float(p["x"]), float(p["y"]))
            for p in L["diem"][(clip, frame)] if p["x"] != "" and p["outside"] == "0"}

# =====================================================================
# ĐÃ CÓ SẴN — bản cơ bản theo video
# =====================================================================
def hoso_danh_tinh_co_ban(L):
    """Video Day 23 · chặng 2: check_danh_tinh.py. Chỉ bắt dạng Ho_Ten và chữ GPS."""
    bt = re.compile(r"[A-Z][a-z]+_[A-Z][a-z]+|GPS|gps")
    for r in L["manifest"]:
        if bt.search(r["file"] + " " + r["ghi_chu"]):
            flag("hoso", r["file"], "file+ghi_chu", "danh_tinh", "cao", "Ô 2", "DANH TINH")

def hoso_thieu_phieu_co_ban(L):
    """Video: ai chưa có mã phiếu thì in THIEU PHIEU. (Bản này còn ngây thơ — xem TODO-1.)"""
    for r in L["manifest"]:
        if not r["consent_id"]:
            flag("hoso", r["file"], "consent_id", "thieu_phieu", "cao", "Ô 2", "THIEU PHIEU")

def dms_bang_su_kien(L):
    """Video Day 21 · chặng 5: check_events.py (đã sửa: nhắm mắt <= 15 frame là quá ngắn)."""
    for clip, evs in L["events"].items():
        for e in evs:
            s, t, ten = int(e["start"]), int(e["end"]), e["event"]
            if t < s:
                flag("dms", clip, f"{t}-{s}", "end_nho_hon_start", "cao", "DMS", f"dòng {e['row']}: end < start")
                continue
            if t - s + 1 < SO_FRAME_TOI_THIEU.get(ten, 1):
                flag("dms", clip, f"{s}-{t}", "su_kien_qua_ngan", "cao", "DMS", f"dòng {e['row']}: {ten} {t-s+1} frame")

def oms_bai1_co_ban(L):
    """Video Day 22 (kiem_oms.py) + Day 23 (check_oms.py đã sửa: chỉ đếm person, trừ 1 người lớn + 1 trẻ)."""
    ten = L["ten_lop"]
    for img, anns in L["anh"].items():
        ghe = defaultdict(list)
        for a in anns:
            if ten[a["category_id"]] != "person":
                continue
            at = a.get("attributes", {})
            thieu = [k for k in ("seat", "age", "belt") if not at.get(k)]
            if thieu:
                flag("oms", img, f"ann={a['id']}", "thieu_thuoc_tinh", "cao", "Bài 1", "THIEU " + ",".join(thieu))
            if at.get("age") == "child" and at.get("seat") == "S1":
                flag("oms", img, f"ann={a['id']}", "tre_ghe_lai", "cao", "Bài 1", "TRE O GHE LAI")
            if at.get("seat"):
                ghe[at["seat"]].append(a)
        for s, ps in ghe.items():
            tuoi = [p.get("attributes", {}).get("age") or "chua_gan" for p in ps]
            if len(ps) > 1 and not (len(ps) == 2 and {"adult", "child"} == set(tuoi)):
                flag("oms", img, "ann=" + ";".join(str(p["id"]) for p in ps), "trung_ghe", "cao", "Bài 1", f"ghế {s}: {tuoi}")

# =====================================================================
# TODO — BẮT BUỘC
# =====================================================================
def _la_clip_synth(row, file_name=""):
    source = str(row.get("source", "") or "").strip().lower()
    return source == "synthetic" or str(file_name).strip().lower().startswith("syn_")


def _da_tick_o(val):
    return str(val or "").strip().lower() in {"1", "true", "x", "tick", "yes", "co", "có"}

def todo1_hoso_phieu(L):
    """TODO-1: Kiểm tra phiếu đồng ý cho clip thật. Gộp theo consent_id."""
    cac_o = ["muc_dich", "du_lieu", "thoi_han", "rut_lai", "lien_he", "don_vi"]
    phieu_raw = (L.get("phieu") or L.get("phieu_dong_y") or {}) if isinstance(L, dict) else {}
    manifest  = (L.get("manifest") or []) if isinstance(L, dict) else []

    def _la_synthetic(r):
        fn  = str(r.get("file") or "").strip().lower()
        src = str(r.get("source") or "").strip().lower()
        return (src in {"synthetic", "synth", "syn", "fake", "generated"}
                or fn.startswith("syn_")
                or "/syn" in fn or "\\syn" in fn)

    def _da_rut(p):
        if str(p.get("rut_lai") or "").strip() in {"1", "true", "yes", "x"}:
            return True
        if str(p.get("trang_thai") or "").strip().lower() == "da_rut":
            return True
        return False

    def _thieu_tick(v):
        if v is None: return True
        return str(v).strip().lower() in {"", "0", "false", "no", "khong", "không"}

    # Chuẩn hóa phiếu
    by_cid, by_pid = {}, {}
    if isinstance(phieu_raw, list):
        for p in phieu_raw:
            if not isinstance(p, dict): continue
            cid = str(p.get("consent_id") or "").strip()
            pid = str(p.get("person_id") or "").strip()
            if cid: by_cid[cid] = p
            if pid: by_pid[pid] = p
    elif isinstance(phieu_raw, dict):
        for k, p in phieu_raw.items():
            if not isinstance(p, dict): continue
            cid = str(p.get("consent_id") or k or "").strip()
            pid = str(p.get("person_id") or k or "").strip()
            if cid: by_cid[cid] = p
            if pid: by_pid[pid] = p

    # Gộp manifest theo consent_id (fallback person_id)
    nhom = {}
    for r in manifest:
        if not isinstance(r, dict): continue
        if _la_synthetic(r): continue
        fn  = str(r.get("file") or "").strip()
        pid = str(r.get("person_id") or "").strip()
        cid = str(r.get("consent_id") or "").strip()
        if not fn: continue
        key = cid or pid or f"__file__:{fn}"
        g = nhom.setdefault(key, {"pid": pid, "cid": cid, "files": []})
        g["files"].append(fn)

    issues = []
    for _, g in nhom.items():
        pid, cid, files = g["pid"], g["cid"], g["files"]
        doi_tuong = ";".join(files)
        phieu = by_cid.get(cid) or by_pid.get(pid)

        if phieu is None:
            issues.append({
                "loi": "thieu_phieu",
                "doi_tuong": doi_tuong,
                "chi_tiet": f"Thiếu phiếu đồng ý cho {len(files)} clip",
            })
            continue

        if _da_rut(phieu):
            issues.append({
                "loi": "phieu_da_rut",
                "doi_tuong": doi_tuong,
                "chi_tiet": f"consent_id {cid or pid} đã rút đồng ý nhưng {len(files)} clip vẫn trong manifest",
            })
            continue

        thieu = [o for o in cac_o if o != "rut_lai" and _thieu_tick(phieu.get(o))]
        if thieu:
            issues.append({
                "loi": "phieu_thieu_muc",
                "doi_tuong": doi_tuong,
                "chi_tiet": "Phiếu thiếu tick mục: " + ", ".join(thieu),
            })

    return issues  # trả list trực tiếp

def todo2_hoso_chia_tap_ma_tran(L):
    """TODO-2 (Ô 1, Ô 3): Kiểm chia tập (synth_trong_test, ro_ri_nguoi) và ma trận phủ (o_thieu)."""
    manifest = L.get("manifest", [])
    nguoi_map = L.get("nguoi", {})
    chia_tap = L.get("chia_tap", {})
    muc_tieu_obj = L.get("muc_tieu") or {}

    man_by_file = {str(r.get("file", "") or "").strip(): r for r in manifest}
    person_splits = defaultdict(set)

    # a) chia_tap: synthetic không nằm ở test; một person_id không ở cả train và test
    for fn, split in chia_tap.items():
        fn_s = str(fn or "").strip()
        sp = str(split or "").strip().lower()
        row = man_by_file.get(fn_s, {})
        pid = str(row.get("person_id", "") or "").strip()

        if sp in {"test", "kiem"} and _la_clip_synth(row, fn_s):
            flag("hoso", fn_s, "split", "synth_trong_test", "cao", "Ô 1",
                 f"file synthetic {fn_s} nằm ở tập {sp}")

        if pid and sp:
            person_splits[pid].add(sp)

    for pid, sps in sorted(person_splits.items()):
        if "train" in sps and ({"test", "kiem"} & sps):
            flag("hoso", pid, "split", "ro_ri_nguoi", "cao", "Ô 1",
                 f"person_id {pid} xuất hiện ở cả train và test")

    # b) Ma trận phủ: đếm clip THẬT theo (phu_kien của người, light)
    dem_o = Counter()
    for r in manifest:
        fn_s = str(r.get("file", "") or "").strip()
        if _la_clip_synth(r, fn_s):
            continue

        pid = str(r.get("person_id", "") or "").strip()
        nguoi = nguoi_map.get(pid, {})
        pk = str(nguoi.get("phu_kien") or r.get("phu_kien") or "khong").strip().lower()
        light = str(r.get("light") or "").strip().lower()
        if pk and light:
            dem_o[f"{pk}|{light}"] += 1

    muc_tieu_raw = muc_tieu_obj.get("muc_tieu_moi_o")
    if isinstance(muc_tieu_raw, dict):
        o_can_kiem = {str(k).strip().lower(): int(v) for k, v in muc_tieu_raw.items()}
    elif isinstance(muc_tieu_raw, (int, float)):
        chi_tieu_chung = int(muc_tieu_raw)
        o_can_kiem = {k: chi_tieu_chung for k in dem_o}
        for k_chuan in ("khau_trang|nang_gat", "khau_trang|ham", "khong|ham"):
            o_can_kiem.setdefault(k_chuan, chi_tieu_chung)
    else:
        o_can_kiem = {}

    for o_key, chi_tieu in o_can_kiem.items():
        hien_tai = dem_o.get(o_key, 0)
        if hien_tai < chi_tieu:
            flag("hoso", "ma_tran", o_key, "o_thieu", "tb", "Ô 3",
                 f"ô {o_key}: {hien_tai} < mục tiêu {chi_tieu}")
def todo3_dms_su_kien_vs_frame(L):
    """TODO-3 (DMS). Đối chiếu hai chiều giữa events.csv và nhãn từng frame:
    a) trong một sự kiện eyes_closed không được có frame eye=open; sự kiện yawn/phone phải có
       ít nhất một nửa số frame mouth=yawn / gaze=phone;
    b) đoạn eye=closed liên tục >= 16 frame, mouth=yawn >= 30, gaze=phone >= 30 mà không có
       sự kiện cùng loại phủ ít nhất một nửa -> thiếu sự kiện.
    Hàm runs() trong cabin_chuan trả về các đoạn liên tiếp.
    Sau giờ thực hành, bổ sung nhãn frame ngoài GIA_TRI và hai sự kiện cùng loại chồng nhau.
    Dùng các mã quy tắc trong bảng mã QC để report được chấm đúng loại lỗi.
    """
    kiem_tra_nham_nhap = [
        ("eye", "closed", "eyes_closed"),
        ("mouth", "yawn", "yawn"),
        ("gaze", "phone", "phone"),
    ]
    for clip, rows in L["frames"].items():
        # Nhãn frame ngoài GIA_TRI
        for cot, tap_hop_le in GIA_TRI.items():
            loi = [int(r["frame"]) for r in rows if r[cot] not in tap_hop_le]
            for s, e in gop_frame(loi):
                flag("dms", clip, f"{s}-{e}", "gia_tri_khong_hop_le", "cao", "DMS",
                     f"cột {cot} có giá trị ngoài GIA_TRI")

        # Đối chiếu sự kiện -> frame
        by_frame = {int(r["frame"]): r for r in rows}
        evs = L["events"].get(clip, [])
        for ev in evs:
            s, t, ten = int(ev["start"]), int(ev["end"]), ev["event"]
            if t < s or ten not in SU_KIEN:
                continue
            fs = [by_frame[f] for f in range(s, t + 1) if f in by_frame]
            if not fs:
                continue
            if ten == "eyes_closed" and any(r["eye"] == "open" for r in fs):
                flag("dms", clip, f"{s}-{t}", "su_kien_vs_frame", "cao", "DMS",
                     f"dòng {ev['row']}: sự kiện eyes_closed có frame eye=open")
            elif ten == "yawn":
                n = sum(1 for r in fs if r["mouth"] == "yawn")
                if n * 2 < len(fs):
                    flag("dms", clip, f"{s}-{t}", "su_kien_vs_frame", "cao", "DMS",
                         f"dòng {ev['row']}: sự kiện yawn chỉ có {n}/{len(fs)} frame mouth=yawn")
            elif ten == "phone":
                n = sum(1 for r in fs if r["gaze"] == "phone")
                if n * 2 < len(fs):
                    flag("dms", clip, f"{s}-{t}", "su_kien_vs_frame", "cao", "DMS",
                         f"dòng {ev['row']}: sự kiện phone chỉ có {n}/{len(fs)} frame gaze=phone")

        # Đối chiếu đoạn frame liên tục -> sự kiện
        for cot, gia_tri, ten_sk in kiem_tra_nham_nhap:
            ev_cung_loai = [
                (int(ev["start"]), int(ev["end"]))
                for ev in evs
                if ev["event"] == ten_sk and int(ev["end"]) >= int(ev["start"])
            ]
            for idx_s, idx_e in runs([r[cot] == gia_tri for r in rows]):
                so_frame = idx_e - idx_s + 1
                if so_frame < SO_FRAME_TOI_THIEU[ten_sk]:
                    continue
                s_f, e_f = int(rows[idx_s]["frame"]), int(rows[idx_e]["frame"])
                duoc_phu = any(
                    max(0, min(e_f, ev_e) - max(s_f, ev_s) + 1) * 2 >= (e_f - s_f + 1)
                    for ev_s, ev_e in ev_cung_loai
                )
                if not duoc_phu:
                    flag("dms", clip, f"{s_f}-{e_f}", "frame_thieu_su_kien", "cao", "DMS",
                         f"{cot}={gia_tri} liên tục {so_frame} frame thiếu sự kiện {ten_sk}")

    # Hai sự kiện cùng loại chồng nhau
    for clip, evs in L["events"].items():
        theo_loai = defaultdict(list)
        for ev in evs:
            s, t = int(ev["start"]), int(ev["end"])
            if t >= s:
                theo_loai[ev["event"]].append((s, t))
        for ten, ds in theo_loai.items():
            ds.sort()
            max_end = None
            for s, t in ds:
                if max_end is not None and s <= max_end:
                    flag("dms", clip, f"{s}-{min(t, max_end)}", "chong_lan", "cao", "DMS",
                         f"hai sự kiện {ten} chồng nhau")
                max_end = t if max_end is None else max(max_end, t)

def todo4_dms_ear(L):
    """TODO-4 (DMS × Bài 3). EAR đối chiếu nhãn eye — NGƯỠNG THEO TỪNG CLIP.
    - EAR mỗi mắt: ear_mat(diem, "mattrai") / ear_mat(diem, "matphai") (6 trên 8 điểm, xem cabin_chuan).
    - Mức "mắt mở" của clip = trung vị EAR ở các frame eye=open của chính clip đó.
    - Cờ đoạn >= 5 frame: eye=open mà EAR < 45% mức mở (mỗi mắt xét riêng).
    Đừng dùng một ngưỡng chung 0,2 cho mọi người: thử rồi xem clip đeo kính trong lô luyện.
    Mỗi cờ là câu hỏi: nhãn sai (mắt nhắm thật) hay điểm Bài 3 sai (lóa kính)? -> mở video.
    """
    for clip, rows in L["frames"].items():
        ds = []
        for r in rows:
            f = int(r["frame"])
            diem = diem_dung_duoc(L, clip, f)
            ds.append((f, r["eye"], ear_mat(diem, "mattrai"), ear_mat(diem, "matphai")))
        open_l = [el for _, eye, el, _ in ds if eye == "open" and el is not None]
        open_r = [er for _, eye, _, er in ds if eye == "open" and er is not None]
        med_l = statistics.median(open_l) if open_l else None
        med_r = statistics.median(open_r) if open_r else None
        if med_l is None and med_r is None:
            continue
        bat_thuong = [
            f for f, eye, el, er in ds
            if eye == "open" and (
                (med_l is not None and el is not None and el < 0.45 * med_l) or
                (med_r is not None and er is not None and er < 0.45 * med_r)
            )
        ]
        for s, e in gop_frame(bat_thuong):
            if e - s + 1 >= 5:
                flag("dms", clip, f"{s}-{e}", "ear_vs_nhan", "tb", "DMS × Bài 3",
                     f"eye=open nhưng EAR < 45% mức mở của clip ({e - s + 1} frame)")

def todo5_bai3_cau_truc(L):
    """TODO-5 (Bài 3, Facial Landmark 50). Với mỗi (clip, frame):
    - Point ID lặp trong group; skeleton thiếu hẳn (mọi điểm của skeleton không có dòng nào);
    - điểm vừa occluded=1 vừa outside=1;
    - trái/phải THEO ẢNH: trung bình x của mattrai (14–21) phải nhỏ hơn matphai (22–29);
      longmaytrai (0–4) nhỏ hơn longmayphai (5–9).
    Gộp các frame liền nhau bằng gop_frame() để báo theo đoạn.
    """
    theo_clip = defaultdict(lambda: defaultdict(list))
    for (clip, frame), pts in L["diem"].items():
        cnt = Counter(int(p["point_id"]) for p in pts)
        if any(v > 1 for v in cnt.values()):
            theo_clip[clip]["trung_point_id"].append(frame)
        co_pids = set(cnt.keys())
        if any(not any(pid in co_pids for pid in pids) for pids in SKELETON.values()):
            theo_clip[clip]["thieu_skeleton"].append(frame)
        if any(p["occluded"] == "1" and p["outside"] == "1" for p in pts):
            theo_clip[clip]["occ_va_out"].append(frame)
        dd = diem_dung_duoc(L, clip, frame)
        for trai, phai in (("mattrai", "matphai"), ("longmaytrai", "longmayphai")):
            xs_l = [dd[pid][0] for pid in SKELETON[trai] if pid in dd]
            xs_r = [dd[pid][0] for pid in SKELETON[phai] if pid in dd]
            if xs_l and xs_r and statistics.mean(xs_l) >= statistics.mean(xs_r):
                theo_clip[clip]["dao_trai_phai"].append(frame)
                break

    mo_ta = {
        "trung_point_id": "Point ID bị lặp trong group",
        "thieu_skeleton": "thiếu hẳn một skeleton",
        "occ_va_out": "điểm vừa occluded=1 vừa outside=1",
        "dao_trai_phai": "đảo trái/phải theo ảnh (x_trai >= x_phai)",
    }
    for clip, quy_tacs in sorted(theo_clip.items()):
        for qt, fs in quy_tacs.items():
            for s, e in gop_frame(fs):
                flag("dms", clip, f"{s}-{e}", qt, "cao", "Bài 3", mo_ta[qt])

def todo6_bai2_mat_na(L):
    """TODO-6 (Bài 2, mặt nạ dây an toàn; category 'seatbelt', attributes part/seat).
    - person belt=fastened mà ghế đó không có mặt nạ part=diagonal;
    - cổ tay (pose 10, 11) Visible nằm trong mặt nạ dây chéo -> mặt nạ phủ tay (chỉ tô pixel nhìn thấy);
    - hai mặt nạ trùng nhau > 30% diện tích mặt nạ nhỏ hơn.
    Gợi ý: vẽ polygon ra ảnh nhị phân bằng PIL.ImageDraw.polygon rồi so pixel (numpy).
    """
    ten = L["ten_lop"]
    kich_thuoc = {im["id"]: (int(im["width"]), int(im["height"]))
                  for im in L["coco"].get("images", [])}

    def tao_mask(ann, w, h):
        m = Image.new("L", (w, h), 0)
        draw = ImageDraw.Draw(m)
        for poly in ann.get("segmentation", []):
            if len(poly) >= 6:
                pts = [(poly[i], poly[i + 1]) for i in range(0, len(poly), 2)]
                draw.polygon(pts, fill=1)
        return np.array(m, dtype=bool)

    for img, anns in L["anh"].items():
        w, h = kich_thuoc[img]
        persons = [a for a in anns if ten[a["category_id"]] == "person"]
        belts = [a for a in anns if ten[a["category_id"]] == "seatbelt"]
        diagonal = [sb for sb in belts
                    if sb.get("attributes", {}).get("part") == "diagonal"]
        masks = {sb["id"]: tao_mask(sb, w, h) for sb in belts}

        for p in persons:
            at = p.get("attributes", {})
            seat = at.get("seat")
            pose = L["pose"].get(p["id"], {})

            def co_vai_visible(pose_d):
                return any(
                    pose_d.get(pid, {}).get("x", "") != ""
                    and pose_d.get(pid, {}).get("occluded") == "0"
                    and pose_d.get(pid, {}).get("outside") == "0"
                    for pid in (6, 7)
                )

            def mask_trong_bbox(sb, p_box):
                if not p_box or len(p_box) < 4 or not sb.get("bbox") or len(sb["bbox"]) < 4:
                    return False
                px, py, pw, ph = map(float, p_box[:4])
                sx, sy, sw, sh = map(float, sb["bbox"][:4])
                cx, cy = sx + sw / 2, sy + sh / 2
                return px <= cx <= px + pw and py <= cy <= py + ph

            co_day_cheo = any(
                sb.get("attributes", {}).get("seat") == seat or mask_trong_bbox(sb, p.get("bbox"))
                for sb in diagonal
            )
            if at.get("belt") == "fastened" and seat and not co_day_cheo and (not pose or co_vai_visible(pose)):
                flag("oms", img, f"ann={p['id']}", "thieu_mat_na", "cao", "Bài 2",
                     f"ghế {seat} belt=fastened thiếu dây chéo")

            for point_id in (10, 11):
                r = pose.get(point_id, {})
                if not (r.get("x", "") != "" and r.get("occluded") == "0"
                        and r.get("outside") == "0"):
                    continue
                pt = (int(round(float(r["x"]))), int(round(float(r["y"]))))
                x, y = pt
                if not (0 <= x < w and 0 <= y < h):
                    continue
                for sb in diagonal:
                    if masks[sb["id"]][y, x]:
                        flag("oms", img, f"ann={sb['id']};{p['id']}",
                             "mat_na_phu_tay", "cao", "Bài 2",
                             f"cổ tay điểm {pt} nằm trong mặt nạ")

        for i, sb1 in enumerate(belts):
            mask1 = masks[sb1["id"]]
            area1 = int(mask1.sum())
            for sb2 in belts[i + 1:]:
                mask2 = masks[sb2["id"]]
                area2 = int(mask2.sum())
                nho_hon = min(area1, area2)
                if nho_hon:
                    inter = int(np.logical_and(mask1, mask2).sum())
                    ti_le = inter / nho_hon
                    if ti_le > 0.30:
                        flag("oms", img, f"ann={sb1['id']};{sb2['id']}",
                             "mat_na_trung", "cao", "Bài 2", f"trùng {ti_le:.0%}")

def todo7_bai4_pose(L):
    """TODO-7 (Bài 4, pose 17 điểm, L = trái ảnh = số lẻ).
    - person không có skeleton nào;
    - điểm vừa occluded=1 vừa outside=1;
    - dưới 6 điểm Visible mà scope khác UNCERTAIN_SCOPE (khi còn mốc đầu 1–5);
    - L/R theo ảnh: x(7) < x(6) và x(13) < x(12). KHÔNG kiểm cổ tay: khoanh tay là hợp lệ.
    """
    ten = L["ten_lop"]
    for img, anns in L["anh"].items():
        for a in anns:
            if ten[a["category_id"]] != "person":
                continue
            pid = a["id"]
            pts = L["pose"].get(pid, {})
            if not pts or not any(r.get("x", "") != "" for r in pts.values()):
                flag("oms", img, f"ann={pid}", "thieu_pose", "cao", "Bài 4",
                     "person không có skeleton pose")
                continue

            occ_out = sorted(
                pt for pt, r in pts.items()
                if r.get("occluded") == "1" and r.get("outside") == "1"
            )
            if occ_out:
                flag("oms", img, f"ann={pid}", "pose_occ_out", "cao", "Bài 4",
                     f"điểm {occ_out} vừa occluded=1 vừa outside=1")

            so_visible = sum(
                1 for r in pts.values()
                if r.get("x", "") != "" and r.get("y", "") != ""
                and r.get("occluded") == "0" and r.get("outside") == "0"
            )
            con_moc_dau = any(
                m in pts and pts[m].get("x", "") != "" and pts[m].get("outside") == "0"
                for m in MOC_DAU
            )
            co_uncertain = any(
                r.get("scope", "").strip() == "UNCERTAIN_SCOPE"
                for r in pts.values()
            )
            if so_visible < NGUONG_POSE_VISIBLE and con_moc_dau and not co_uncertain:
                flag("oms", img, f"ann={pid}", "pose_thieu_scope", "cao", "Bài 4",
                     f"chỉ có {so_visible}/17 điểm Visible (< {NGUONG_POSE_VISIBLE}) nhưng thiếu UNCERTAIN_SCOPE")

            cap_dao = []
            for p_r, p_l in ((6, 7), (12, 13)):
                rr, rl = pts.get(p_r), pts.get(p_l)
                if (rr and rl and rr.get("x", "") != "" and rl.get("x", "") != ""
                        and rr.get("outside") == "0" and rl.get("outside") == "0"):
                    xr, xl = float(rr["x"]), float(rl["x"])
                    if xl >= xr:
                        cap_dao.append(f"x({p_l})={xl:.1f}>=x({p_r})={xr:.1f}")
            if cap_dao:
                flag("oms", img, f"ann={pid}", "pose_dao_lr", "cao", "Bài 4",
                     "đảo trái/phải theo ảnh: " + ", ".join(cap_dao))

# =====================================================================
# TUỲ CHỌN (+)
# =====================================================================
def tuychon_danh_tinh_nang_cao(L):
    """(+) Bắt cả 'tran.thi.binh_...' (họ phổ biến, chữ thường), toạ độ không có chữ GPS,
    biển số kiểu 30A-512.34. Và đừng cờ 'GPS tắt' — không có toạ độ thì không lộ vị trí."""
    pass

def tuychon_dms_mar_kich_ban(L):
    """(+) MAR (môi trong 42/46, 44/48) cao >= 10 frame mà mouth không phải yawn; số sự kiện
    theo kich_ban.csv (cột su_kien_ky_vong) khác số sự kiện đã gán -> cờ cấp clip (vi_tri trống)."""
    for clip, rows in L["frames"].items():
        bat_thuong = []
        for r in rows:
            if r["mouth"] == "yawn":
                continue
            f = int(r["frame"])
            m = mar(diem_dung_duoc(L, clip, f))
            if m is not None and m > 0.5:
                bat_thuong.append(f)
        for s, e in gop_frame(bat_thuong):
            if e - s + 1 >= 10:
                flag("dms", clip, f"{s}-{e}", "mar_vs_nhan", "thap", "DMS (+)",
                     f"MAR > 0.5 nhưng mouth!=yawn ({e - s + 1} frame)")

    for r in L["manifest"]:
        clip = os.path.splitext(r["file"])[0]
        if clip not in L["frames"] and clip not in L["events"]:
            continue
        kb = L["kich_ban"].get(r["scenario"])
        if not kb:
            continue
        ky_vong = Counter()
        for muc in kb["su_kien_ky_vong"].split(";"):
            muc = muc.strip()
            if "=" in muc:
                ten, sl = muc.split("=", 1)
                ky_vong[ten.strip()] = int(sl.strip())
        thuc_te = Counter(
            ev["event"] for ev in L["events"].get(clip, [])
            if int(ev["end"]) >= int(ev["start"]) and ev["event"] in SU_KIEN
        )
        if thuc_te != ky_vong:
            flag("dms", clip, "", "lech_kich_ban", "thap", "DMS (+)",
                 f"kịch bản {r['scenario']}: kỳ vọng {dict(ky_vong)}, thực tế {dict(thuc_te)}")

def tuychon_oms_nang_cao(L):
    """(+) seat theo hông (trung điểm pose 12–13 nằm trong vùng ghế nào, so_do_ghe.json);
    belt=fastened mà hai vai không Visible; person nằm trong box child_seat nhưng khác seat;
    child_seat không có trẻ -> ứng viên 'ghế trống hay thiếu nhãn trẻ' (mức thấp, phải mở ảnh)."""
    ten = L["ten_lop"]

    def tam_nam_trong_box(p, box):
        if not p.get("bbox") or len(p["bbox"]) < 4 or len(box) < 4:
            return False
        x, y, bw, bh = map(float, p["bbox"][:4])
        bx, by, bbw, bbh = map(float, box[:4])
        cx, cy = x + bw / 2, y + bh / 2
        return bx <= cx <= bx + bbw and by <= cy <= by + bbh

    for img, anns in L["anh"].items():
        persons = [a for a in anns if ten[a["category_id"]] == "person"]
        child_seats = [a for a in anns if ten[a["category_id"]] == "child_seat"]

        ghe_trung = set()
        ghe_ps = defaultdict(list)
        for p in persons:
            s = p.get("attributes", {}).get("seat")
            if s:
                ghe_ps[s].append(p)
        for s, ps in ghe_ps.items():
            tuoi = [x.get("attributes", {}).get("age") or "chua_gan" for x in ps]
            if len(ps) > 1 and not (len(ps) == 2 and {"adult", "child"} == set(tuoi)):
                ghe_trung.add(s)

        for p in persons:
            at = p.get("attributes", {})
            pose = L["pose"].get(p["id"], {})

            # So ghế gán với trung điểm hai hông (bỏ qua nếu đã dính cờ trung_ghe ở Bài 1).
            hongs = [pose.get(pid, {}) for pid in (12, 13)]
            if at.get("seat") not in ghe_trung and all(
                    r.get("x", "") != "" and r.get("y", "") != ""
                    and r.get("outside") == "0" for r in hongs):
                x12, y12 = float(hongs[0]["x"]), float(hongs[0]["y"])
                x13, y13 = float(hongs[1]["x"]), float(hongs[1]["y"])
                mx, my = (x12 + x13) / 2, (y12 + y13) / 2
                ghe_hong = [s for s, box in L["vung_ghe"].items()
                            if float(box[0]) <= mx <= float(box[2])
                            and float(box[1]) <= my <= float(box[3])]
                if len(ghe_hong) == 1 and ghe_hong[0] != at.get("seat"):
                    flag("oms", img, f"ann={p['id']}", "seat_theo_hong",
                         "tb", "OMS+",
                         f"hông nằm ở ghế {ghe_hong[0]} nhưng nhãn seat={at.get('seat')}")

            if pose and at.get("belt") == "fastened":
                vai = [pose.get(pid, {}) for pid in (6, 7)]
                co_vai_visible = any(
                    r and r.get("x", "") != "" and r.get("y", "") != ""
                    and r.get("occluded") == "0" and r.get("outside") == "0"
                    for r in vai)
                if not co_vai_visible:
                    flag("oms", img, f"ann={p['id']}", "belt_khong_can_cu",
                         "tb", "OMS+", "belt=fastened nhưng cả hai vai không Visible")

            # Người nằm trong box ghế trẻ nhưng thuộc ghế khác.
            for cs in child_seats:
                if (tam_nam_trong_box(p, cs.get("bbox", []))
                        and at.get("seat") != cs.get("attributes", {}).get("seat")):
                    flag("oms", img, f"ann={p['id']};{cs['id']}", "ghe_tre_lech",
                         "cao", "OMS+", "tâm person nằm trong bbox child_seat nhưng seat khác")

        # Ghế trẻ không có trẻ cùng ghế và cũng không có person nằm trong box.
        for cs in child_seats:
            seat_cs = cs.get("attributes", {}).get("seat")
            co_tre = any(
                p.get("attributes", {}).get("age") == "child"
                and (p.get("attributes", {}).get("seat") == seat_cs
                     or tam_nam_trong_box(p, cs.get("bbox", [])))
                for p in persons)
            if not co_tre:
                flag("oms", img, f"ann={cs['id']}", "ghe_tre_khong_tre",
                     "thap", "OMS+", "ghế trống hay thiếu nhãn trẻ")

def tuychon_bai3_vi_tri(L):
    """(+) điểm ngoài hộp mặt; skeleton nhảy > 10% bề rộng mặt giữa hai frame;
    thứ tự dọc mắt < mũi < miệng (mức thấp: mặt ngửa với camera táp-lô là hợp lệ)."""
    theo_clip = defaultdict(lambda: defaultdict(list))
    for clip, frows in L["frames"].items():
        prev_tam = {}
        prev_f = None
        prev_skip_nhay = False
        for r in frows:
            f = int(r["frame"])
            x1, y1, x2, y2 = float(r["face_x1"]), float(r["face_y1"]), float(r["face_x2"]), float(r["face_y2"])
            w = x2 - x1
            dd = diem_dung_duoc(L, clip, f)
            if not dd:
                prev_tam = {}; prev_f = f; prev_skip_nhay = True
                continue
            ngoai_hop = any(x < x1 or x > x2 or y < y1 or y > y2 for x, y in dd.values())
            if ngoai_hop:
                theo_clip[clip]["diem_ngoai_hop"].append(f)
            dao_lr = any(
                (xs_l := [dd[p][0] for p in SKELETON[trai] if p in dd])
                and (xs_r := [dd[p][0] for p in SKELETON[phai] if p in dd])
                and statistics.mean(xs_l) >= statistics.mean(xs_r)
                for trai, phai in (("mattrai", "matphai"), ("longmaytrai", "longmayphai"))
            )
            skip_nhay = ngoai_hop or dao_lr

            tam_hien_tai = {}
            nhay = False
            for skel, pids in SKELETON.items():
                pts_s = [dd[pid] for pid in pids if pid in dd]
                if pts_s:
                    cx = statistics.mean(p[0] for p in pts_s)
                    cy = statistics.mean(p[1] for p in pts_s)
                    tam_hien_tai[skel] = (cx, cy)
                    if not skip_nhay and not prev_skip_nhay and prev_f == f - 1 and skel in prev_tam and w > 0:
                        if math.hypot(cx - prev_tam[skel][0], cy - prev_tam[skel][1]) > 0.10 * w:
                            nhay = True
            if nhay:
                theo_clip[clip]["nhay_diem"].append(f)
            prev_tam = tam_hien_tai
            prev_f = f
            prev_skip_nhay = skip_nhay

            y_mat = [dd[p][1] for p in SKELETON["mattrai"] + SKELETON["matphai"] if p in dd]
            y_mui = [dd[p][1] for p in SKELETON["songmui"] if p in dd]
            y_mieng = [dd[p][1] for p in SKELETON["moingoai"] + SKELETON["moitrong"] if p in dd]
            if y_mat and y_mui and y_mieng:
                if not (statistics.mean(y_mat) < statistics.mean(y_mui) < statistics.mean(y_mieng)):
                    theo_clip[clip]["thu_tu_doc"].append(f)

    muc_do = {"diem_ngoai_hop": "tb", "nhay_diem": "tb", "thu_tu_doc": "thap"}
    mo_ta = {
        "diem_ngoai_hop": "điểm Bài 3 nằm ngoài hộp mặt",
        "nhay_diem": "tâm skeleton nhảy > 10% bề rộng mặt giữa 2 frame liên tiếp",
        "thu_tu_doc": "thứ tự dọc mắt < mũi < miệng không đúng (kiểm tra mặt ngửa)",
    }
    for clip, quy_tacs in sorted(theo_clip.items()):
        for qt, fs in quy_tacs.items():
            for s, e in gop_frame(fs):
                flag("dms", clip, f"{s}-{e}", qt, muc_do[qt], "Bài 3", mo_ta[qt])

# =====================================================================
def main():
    FLAGS.clear()
    ap = argparse.ArgumentParser()
    ap.add_argument("lo")
    ap.add_argument("--out", default="report.csv")
    a = ap.parse_args()
    L = nap_lo(a.lo)
    for fn in (
        hoso_danh_tinh_co_ban,
        # hoso_thieu_phieu_co_ban,  # Đã thay bằng todo1_hoso_phieu
        dms_bang_su_kien,
        oms_bai1_co_ban,
        todo1_hoso_phieu,
        todo2_hoso_chia_tap_ma_tran,
        todo3_dms_su_kien_vs_frame,
        todo4_dms_ear,
        todo5_bai3_cau_truc,
        todo6_bai2_mat_na,
        todo7_bai4_pose,
        tuychon_danh_tinh_nang_cao,
        tuychon_dms_mar_kich_ban,
        tuychon_oms_nang_cao,
        tuychon_bai3_vi_tri,
    ):
        fn(L)
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f, fieldnames=["phan", "doi_tuong", "vi_tri", "quy_tac", "muc", "bai", "chi_tiet"]
        )
        w.writeheader()
        w.writerows(FLAGS)
    c = Counter((x["phan"], x["quy_tac"]) for x in FLAGS)
    print(f"{len(FLAGS)} cờ -> {a.out}")
    for (p, q), n in sorted(c.items()):
        print(f"  {p:5s} {q:22s} {n}")

if __name__ == "__main__":
    main()
