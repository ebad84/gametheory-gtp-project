"""Shared helpers: parsing FreeSurfer stats files and node metadata (OASIS project)."""
from pathlib import Path
import numpy as np
import pandas as pd

SUBCORTICAL_BASE = ["Thalamus-Proper", "Caudate", "Putamen", "Pallidum",
                    "Hippocampus", "Amygdala", "Accumbens-area"]
SUBCORTICAL = [f"{side}-{s}" for side in ("Left", "Right") for s in SUBCORTICAL_BASE]
DROP_CORTICAL = {"Medial_wall", "Unknown", "unknown"}
LOBES = ["frontal", "sensorimotor", "parietal", "temporal", "occipital",
         "cingulate", "insula", "subcortical"]


def parse_stats_table(path):
    """Parse a FreeSurfer *.stats file into a DataFrame using its '# ColHeaders' line."""
    headers, rows = None, []
    with open(path) as fh:
        for line in fh:
            if line.startswith("# ColHeaders"):
                headers = line.split()[2:]
            elif line.strip() and not line.startswith("#"):
                rows.append(line.split())
    if headers is None:
        raise ValueError(f"no ColHeaders in {path}")
    df = pd.DataFrame(rows, columns=headers)
    for c in df.columns:
        if c != "StructName":
            df[c] = pd.to_numeric(df[c])
    return df


def lobe_of(node):
    """Coarse anatomical group of a node name (used only for colouring/ordering)."""
    if node in SUBCORTICAL:
        return "subcortical"
    n = node.split("_", 1)[1].lower()
    if "cingul" in n or "pericallosal" in n:
        return "cingulate"
    if "insul" in n or "lat_fissure" in n or "circular" in n:
        return "insula"
    if "central" in n:
        return "sensorimotor"
    if any(k in n for k in ("lingual", "calcarine", "cuneus", "pole_occipital")):
        return "occipital"
    if "parieto" in n:
        return "parietal"
    if "temp" in n or "fusiform" in n or "parahippo" in n or "collateral" in n:
        return "temporal"
    if "occip" in n:
        return "occipital"
    if any(k in n for k in ("pariet", "precuneus", "intermedius")):
        return "parietal"
    if any(k in n for k in ("front", "orbit", "rectus", "subcallosal")):
        return "frontal"
    return "other"


def hemi_of(node):
    if node.startswith(("lh_", "Left-")):
        return "L"
    return "R"


def load_subject_dirs(data_dir):
    return sorted(p for p in Path(data_dir).iterdir() if p.is_dir() and p.name.startswith("stats_"))


def load_features(data_dir):
    """Return (volume_df, thickness_df): rows = subject ID, columns = node names.

    cortex  : a2005s atlas GrayVol / ThickAvg (Medial_wall & Unknown dropped)
    subcort : aseg Volume_mm3 for 14 structures (thalamus, caudate, putamen, pallidum,
              hippocampus, amygdala, accumbens; both hemispheres). Thickness is NaN there.
    """
    vols, thick = {}, {}
    for d in load_subject_dirs(data_dir):
        sid = d.name.replace("stats_", "")
        v, t = {}, {}
        for hemi in ("lh", "rh"):
            df = parse_stats_table(d / f"{hemi}.aparc.a2005s.stats")
            for _, r in df.iterrows():
                if r["StructName"] in DROP_CORTICAL:
                    continue
                v[f"{hemi}_{r['StructName']}"] = r["GrayVol"]
                t[f"{hemi}_{r['StructName']}"] = r["ThickAvg"]
        aseg = parse_stats_table(d / "aseg.stats").set_index("StructName")["Volume_mm3"]
        for s in SUBCORTICAL:
            v[s] = aseg[s]
        vols[sid], thick[sid] = v, t
    return pd.DataFrame(vols).T, pd.DataFrame(thick).T


def load_labels(data_dir):
    lab = pd.read_csv(Path(data_dir) / "oasis_cross-sectional.csv")
    lab = lab.rename(columns={"M/F": "Sex"}).set_index("ID")
    return lab
