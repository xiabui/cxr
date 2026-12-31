"""Look for JSRT and VinDr-CXR images in the RAD-DINO training-image list.

The list is `training_images.csv` in the Hugging Face repository
microsoft/rad-dino (95 MB, not redistributed here). Usage:

    python check_raddino_overlap.py training_images.csv

Three tests: exact match against the 1,426 VinDr-CXR identifiers evaluated in
the paper; the identifier FORMAT of each data set (JSRT: JPCLN/JPCNN + 3 digits;
VinDr-CXR: 32 hexadecimal characters), which also covers images we did not
evaluate; and either data set's name anywhere in a path. Identifiers cannot
reveal an image that was copied into another data set under a new name.
"""
import collections, csv, hashlib, json, re, sys

path = sys.argv[1]
sha = hashlib.sha256(open(path, "rb").read()).hexdigest()
rows = list(csv.DictReader(open(path)))
names = {r["image_id"] for r in rows}
names |= {r["rel_image_path"].split("/")[-1].rsplit(".", 1)[0] for r in rows}

vindr = {i["image"] for i in
         json.load(open("runs/scores_vindr_m21.json"))["images"]}
assert len(vindr) == 1426 and all(re.fullmatch(r"[0-9a-f]{32}", v) for v in vindr)

out = {
    "file_sha256": sha,
    "n_images": len(rows),
    "per_source": collections.Counter(
        r["rel_image_path"].split("/")[0] for r in rows),
    "vindr_ids_tested": len(vindr),
    "vindr_ids_found": len(vindr & names),
    "vindr_format_found": sum(bool(re.fullmatch(r"[0-9a-f]{32}", n)) for n in names),
    "jsrt_format_found": sum(bool(re.search(r"JPC[LN]N\d{3}", n, re.I)) for n in names),
    "name_found_in_path": sum(bool(re.search(r"jsrt|vin-?dr|vinbig", r["rel_image_path"], re.I))
                              for r in rows),
}
json.dump(out, open("runs/raddino_overlap.json", "w"), indent=1)
print(json.dumps(out, indent=1))
