import csv, io, os, urllib.parse, urllib.request
from pathlib import Path

from django.apps import apps
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from PIL import Image, ImageOps

DRY_RUN = False
CLOUD_NAME = "l1rxkete"   
EXTS = (".jpg", ".jpeg", ".png", ".webp")

TARGETS = [
    ("accounts", "Profile", "profile_picture"),
    ("events", "Event", "banner"),
    ("food", "Item", "image"),
    ("food", "Bundle", "image"),
    ("activities", "Activity", "image"),
    ("eventful", "Eventful", "image"),
    ("punguza", "Punguza", "image"),
    ("students", "Students", "image"),
    ("recipes", "RecipePhoto", "image"),
    ("thrift", "ThriftPhoto", "image"),
    ("december", "DecemberPost", "image"),
]


def fetch(name):
    if name.startswith("media/"):  
        url = f"https://res.cloudinary.com/{CLOUD_NAME}/image/upload/" + urllib.parse.quote(name, safe="/")
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                return r.read()
        except Exception as e:
            print("   download failed:", e)
            return None
    for root in (Path("."), Path("static"), Path("media")):  # local file
        for cand in [root / name] + [root / (name + e) for e in EXTS]:
            if cand.is_file():
                return cand.read_bytes()
    return None


def new_key(name):
    base = name[len("media/"):] if name.startswith("media/") else name
    stem, ext = os.path.splitext(base)
    if ext.lower() in EXTS:
        base = stem
    return base.replace("\\", "/") + ".webp"


log = open("r2_migration_log.csv", "a", newline="", encoding="utf-8")
writer = csv.writer(log)

for app_label, model_name, field_name in TARGETS:
    Model = apps.get_model(app_label, model_name)
    qs = Model.objects.exclude(**{field_name: ""}).exclude(**{field_name + "__isnull": True})
    print(f"\n--- {app_label}.{model_name}: {qs.count()} record(s) ---")
    for obj in qs:
        name = getattr(obj, field_name).name
        if default_storage.exists(name):
            print(f"skip (already in R2): {name}")
            continue
        data = fetch(name)
        if data is None:
            print(f"MISSING: pk={obj.pk} {name}")
            continue
        target = new_key(name)
        print(f"{name}  ->  {target}")
        if DRY_RUN:
            continue
        with Image.open(io.BytesIO(data)) as img:
            img = ImageOps.exif_transpose(img)
            if img.width > 1200:
                img = img.resize((1200, int(img.height * 1200 / img.width)), Image.LANCZOS)
            buf = io.BytesIO()
            mode = "RGBA" if img.mode in ("RGBA", "LA", "P") else "RGB"
            img.convert(mode).save(buf, "WEBP", quality=78, method=6)
        saved = default_storage.save(target, ContentFile(buf.getvalue()))
        Model.objects.filter(pk=obj.pk).update(**{field_name: saved})
        writer.writerow([f"{app_label}.{model_name}", field_name, obj.pk, name, saved])
        log.flush()

log.close()
print("\nDry run only." if DRY_RUN else "\nDone.")