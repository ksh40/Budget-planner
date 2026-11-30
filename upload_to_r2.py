import os, mimetypes, boto3
from pathlib import Path

s3 = boto3.client(
    "s3",
    endpoint_url=f"https://{os.environ['R2_ACCOUNT_ID']}.r2.cloudflarestorage.com",
    aws_access_key_id=os.environ["R2_ACCESS_KEY_ID"],
    aws_secret_access_key=os.environ["R2_SECRET_ACCESS_KEY"],
    region_name="auto",
)
root = Path("media")
for f in root.rglob("*"):
    if f.is_file() and "verification_docs" not in f.parts:
        key = f.relative_to(root).as_posix()
        ctype = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
        s3.upload_file(str(f), "ukonangapi-media", key,
                       ExtraArgs={"ContentType": ctype,
                                  "CacheControl": "public, max-age=31536000"})
        print("uploaded", key)