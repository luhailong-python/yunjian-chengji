import datetime
import json
import pathlib
import shutil
import sys

WORKSPACE = pathlib.Path(__file__).resolve().parent.parent
ART_CANDIDATES = [
    WORKSPACE / "art",
    pathlib.Path(r"E:\work\image\OpenSC2K_20261026_061035"),
]
CLIENT_RES_ROOT = WORKSPACE / "client" / "Assets" / "Resources"
ART_OUT_ROOT = CLIENT_RES_ROOT / "YunjianArt"
CATALOG_OUT = CLIENT_RES_ROOT / "Yunjian" / "art-catalog.json"


def find_art_root():
    for cand in ART_CANDIDATES:
        if (cand / "assets" / "art-pack-manifest.json").is_file():
            return cand.resolve()
    raise RuntimeError(f"Could not find art-pack-manifest.json in {ART_CANDIDATES}")


def copy_asset(src_file: pathlib.Path, rel_res_path_no_ext: str):
    ext = src_file.suffix.lower()
    dst = CLIENT_RES_ROOT / (rel_res_path_no_ext + ext)
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not dst.exists() or dst.stat().st_size != src_file.stat().st_size:
        shutil.copy2(src_file, dst)
    return rel_res_path_no_ext.replace("\\", "/")


def pick_tier_output(outputs, tier="medium"):
    if not isinstance(outputs, list):
        return None
    for preferred in (tier, "medium", "large", "small"):
        for o in outputs:
            if not isinstance(o, dict):
                continue
            sc = o.get("scale") or o.get("view")
            if sc == preferred and o.get("file"):
                return o
    return outputs[0] if outputs and isinstance(outputs[0], dict) else None


def compute_pivot_from_output(out_obj, default_px=0.5, default_py=0.25):
    if not isinstance(out_obj, dict):
        return default_px, default_py
    p = out_obj.get("pivotUnityBottomLeftUV") or out_obj.get("unityPivotBottomLeftUV")
    if isinstance(p, list) and len(p) == 2:
        return float(p[0]), float(p[1])
    anchor = out_obj.get("anchorTopLeftXY")
    size = out_obj.get("size") or out_obj.get("canvas")
    if isinstance(anchor, list) and len(anchor) == 2 and isinstance(size, list) and len(size) == 2 and size[0] > 0 and size[1] > 0:
        px = float(anchor[0]) / float(size[0])
        py = 1.0 - (float(anchor[1]) / float(size[1]))
        return round(px, 5), round(py, 5)
    return default_px, default_py


def ppu_for_tier(tier, out_obj=None):
    if isinstance(out_obj, dict) and out_obj.get("pixelsPerUnit"):
        return float(out_obj["pixelsPerUnit"])
    if tier == "large":
        return 256.0
    if tier == "small":
        return 64.0
    return 128.0


def main():
    tier = sys.argv[1] if len(sys.argv) > 1 else "medium"
    art_root = find_art_root()
    print(f"[sync_art] Source art root : {art_root}")
    print(f"[sync_art] Target client   : {ART_OUT_ROOT}")
    print(f"[sync_art] Scale tier      : {tier}")

    world_entries = []
    seen_world = set()
    ui_entries = []
    seen_ui = set()

    # 1. Standing buildings & nature (151 items)
    st = json.loads((art_root / "assets/world/standing/manifest.json").read_text(encoding="utf-8"))
    for a in st.get("assets", []):
        aid = a.get("assetId")
        if not aid or aid in seen_world:
            continue
        out = pick_tier_output(a.get("outputs", []), tier)
        if not out or not out.get("file"):
            continue
        src = art_root / out["file"].replace("\\", "/")
        if not src.is_file():
            continue
        res_path = copy_asset(src, f"YunjianArt/world/standing/{aid}")
        px, py = compute_pivot_from_output(out, 0.5, 0.25)
        fp = a.get("footprint") or [1, 1]
        world_entries.append({
            "assetId": aid,
            "sourceName": a.get("sourceName", aid),
            "displayNameZh": a.get("sourceName", aid),
            "family": a.get("family", "standing"),
            "category": "standing",
            "footprintW": int(fp[0]) if len(fp) >= 2 else 1,
            "footprintH": int(fp[1]) if len(fp) >= 2 else 1,
            "buildCost": 100 * max(1, int(fp[0]) * int(fp[1])),
            "pivotX": px,
            "pivotY": py,
            "pixelsPerUnit": ppu_for_tier(tier, out),
            "resourcePath": res_path,
            "sourceFile": out["file"],
        })
        seen_world.add(aid)

    # 2. Infrastructure & terrain (139 items)
    inf = json.loads((art_root / "assets/world/infrastructure-final/manifest.json").read_text(encoding="utf-8"))
    for a in inf.get("assets", []):
        aid = a.get("assetId")
        if not aid or aid in seen_world:
            continue
        out = pick_tier_output(a.get("outputs", []), tier)
        rel_file = out.get("file") if out else a.get("preferredFile")
        if not rel_file:
            continue
        src = art_root / rel_file.replace("\\", "/")
        if not src.is_file():
            continue
        res_path = copy_asset(src, f"YunjianArt/world/infra/{aid}")
        px, py = compute_pivot_from_output(out, 0.5, 0.5)
        fp = a.get("sourceFootprint") or [1, 1]
        world_entries.append({
            "assetId": aid,
            "sourceName": a.get("sourceName", aid),
            "displayNameZh": a.get("sourceName", aid),
            "family": a.get("family", "infrastructure"),
            "category": "infrastructure",
            "footprintW": int(fp[0]) if len(fp) >= 2 else 1,
            "footprintH": int(fp[1]) if len(fp) >= 2 else 1,
            "buildCost": 40,
            "pivotX": px,
            "pivotY": py,
            "pixelsPerUnit": ppu_for_tier(tier, out),
            "resourcePath": res_path,
            "sourceFile": rel_file,
        })
        seen_world.add(aid)

    # 3. Bridges, tunnels & highways (39 items)
    net = json.loads((art_root / "assets/world/networks/final-33-35/manifest.json").read_text(encoding="utf-8"))
    for key in ("assets", "variants"):
        for a in net.get(key, []):
            aid = a.get("assetId")
            if not aid or aid in seen_world:
                continue
            rel_file = None
            out = pick_tier_output(a.get("outputs", []), tier)
            if out and out.get("file"):
                rel_file = out["file"]
            elif isinstance(a.get("scaleOutputs"), dict) and tier in a["scaleOutputs"]:
                so = a["scaleOutputs"][tier]
                if isinstance(so, dict) and so.get("file"):
                    rel_file = so["file"]
                    out = so
            if not rel_file:
                rel_file = a.get("preferredFile") or a.get("file")
            if not rel_file:
                continue
            src = art_root / rel_file.replace("\\", "/")
            if not src.is_file():
                continue
            res_path = copy_asset(src, f"YunjianArt/world/bridges/{aid}")
            px, py = compute_pivot_from_output(out, 0.5, 0.3125)
            fp = a.get("footprint") or [1, 1]
            world_entries.append({
                "assetId": aid,
                "sourceName": a.get("sourceAssetId", aid),
                "displayNameZh": aid,
                "family": "bridges-tunnels",
                "category": "bridges",
                "footprintW": int(fp[0]) if len(fp) >= 2 else 1,
                "footprintH": int(fp[1]) if len(fp) >= 2 else 1,
                "buildCost": 200,
                "pivotX": px,
                "pivotY": py,
                "pixelsPerUnit": ppu_for_tier(tier, out),
                "resourcePath": res_path,
                "sourceFile": rel_file,
            })
            seen_world.add(aid)

    # 4. Common UI controls (51 items with exact 9-slice borders)
    cm = json.loads((art_root / "assets/common-manifest.json").read_text(encoding="utf-8"))
    for a in cm.get("assets", []):
        uid = a.get("id")
        rel_file = a.get("file")
        if not uid or not rel_file or uid in seen_ui:
            continue
        src = art_root / rel_file.replace("\\", "/")
        if not src.is_file():
            continue
        res_path = copy_asset(src, f"YunjianArt/ui/common/{uid}")
        b = a.get("borderLeftBottomRightTop") or [0, 0, 0, 0]
        piv = a.get("pivot") or [0.5, 0.5]
        ui_entries.append({
            "id": uid,
            "category": "common",
            "width": int(a.get("width", 0)),
            "height": int(a.get("height", 0)),
            "borderL": int(b[0]) if len(b) == 4 else 0,
            "borderB": int(b[1]) if len(b) == 4 else 0,
            "borderR": int(b[2]) if len(b) == 4 else 0,
            "borderT": int(b[3]) if len(b) == 4 else 0,
            "pivotX": float(piv[0]) if len(piv) == 2 else 0.5,
            "pivotY": float(piv[1]) if len(piv) == 2 else 0.5,
            "resourcePath": res_path,
            "sourceFile": rel_file,
        })
        seen_ui.add(uid)

    # 5. 32 Toolbar Icons
    ic = json.loads((art_root / "assets/icons-manifest.json").read_text(encoding="utf-8"))
    for a in ic.get("icons", []):
        uid = a.get("id")
        rel_file = a.get("file")
        if not uid or not rel_file or uid in seen_ui:
            continue
        src = art_root / rel_file.replace("\\", "/")
        if not src.is_file():
            continue
        res_path = copy_asset(src, f"YunjianArt/ui/icons/{uid}")
        ui_entries.append({
            "id": uid,
            "category": "icon",
            "width": int(a.get("width", 384)),
            "height": int(a.get("height", 384)),
            "borderL": 0, "borderB": 0, "borderR": 0, "borderT": 0,
            "pivotX": 0.5, "pivotY": 0.5,
            "resourcePath": res_path,
            "sourceFile": rel_file,
        })
        seen_ui.add(uid)

    # 6. Overlays (footprint_valid, footprint_invalid, tile_hover, etc.)
    ov = json.loads((art_root / "assets/overlays-manifest.json").read_text(encoding="utf-8"))
    for a in ov.get("assets", []):
        uid = a.get("id")
        rel_file = a.get("file")
        if not uid or not rel_file or uid in seen_ui:
            continue
        src = art_root / rel_file.replace("\\", "/")
        if not src.is_file():
            continue
        res_path = copy_asset(src, f"YunjianArt/ui/overlays/{uid}")
        ui_entries.append({
            "id": uid,
            "category": "overlay",
            "width": int(a.get("width", 256)),
            "height": int(a.get("height", 128)),
            "borderL": 0, "borderB": 0, "borderR": 0, "borderT": 0,
            "pivotX": 0.5, "pivotY": 0.5,
            "resourcePath": res_path,
            "sourceFile": rel_file,
        })
        seen_ui.add(uid)

    # 7. Backgrounds & Branding Logo
    for bg_file in sorted((art_root / "assets/backgrounds").glob("*.png")):
        uid = bg_file.stem
        if uid in seen_ui:
            continue
        res_path = copy_asset(bg_file, f"YunjianArt/ui/backgrounds/{uid}")
        ui_entries.append({
            "id": uid,
            "category": "background",
            "width": 1672, "height": 941,
            "borderL": 0, "borderB": 0, "borderR": 0, "borderT": 0,
            "pivotX": 0.5, "pivotY": 0.5,
            "resourcePath": res_path,
            "sourceFile": str(bg_file.relative_to(art_root)).replace("\\", "/"),
        })
        seen_ui.add(uid)

    br = json.loads((art_root / "assets/branding/yunjian-chengji/manifest.json").read_text(encoding="utf-8"))
    for a in br.get("exports", []):
        uid = a.get("assetId")
        rel_file = a.get("file")
        if not uid or not rel_file or uid in seen_ui:
            continue
        src = art_root / rel_file.replace("\\", "/")
        if not src.is_file():
            continue
        res_path = copy_asset(src, f"YunjianArt/ui/branding/{uid}")
        ui_entries.append({
            "id": uid,
            "category": "branding",
            "width": int(a.get("width", 1024)),
            "height": int(a.get("height", 448)),
            "borderL": 0, "borderB": 0, "borderR": 0, "borderT": 0,
            "pivotX": 0.5, "pivotY": 0.5,
            "resourcePath": res_path,
            "sourceFile": rel_file,
        })
        seen_ui.add(uid)

    # 8. Primary Chinese UI font (NotoSansSC-VF.ttf + OFL license)
    for fn in ("NotoSansSC-VF.ttf", "Sans-OFL.txt"):
        src = art_root / "assets" / "fonts" / fn
        if src.is_file():
            dst = ART_OUT_ROOT / "fonts" / fn
            dst.parent.mkdir(parents=True, exist_ok=True)
            if not dst.exists() or dst.stat().st_size != src.stat().st_size:
                shutil.copy2(src, dst)

    CATALOG_OUT.parent.mkdir(parents=True, exist_ok=True)
    catalog = {
        "gameName": "云间城记",
        "tier": tier,
        "generatedAtUtc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "worldAssets": world_entries,
        "uiAssets": ui_entries,
    }
    CATALOG_OUT.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")

    total_bytes = sum(f.stat().st_size for f in ART_OUT_ROOT.rglob("*") if f.is_file())
    print(f"[sync_art] DONE: {len(world_entries)} world assets + {len(ui_entries)} UI assets synced ({total_bytes/1024/1024:.1f} MB)")
    print(f"[sync_art] Catalog written to {CATALOG_OUT}")


if __name__ == "__main__":
    main()
