Remove-Item .\dist, .\.cf-build -Recurse -Force -ErrorAction SilentlyContinue

$folders = "accounts","activities","analytics","blockchain","core","december",
  "emailsetup","eventful","evently","events","feedback","flagging","food",
  "gifts","notifications","plan","punguza","recipes","search","students",
  "templates","thrift","wangapi"

foreach ($f in $folders) {
    robocopy $f "dist\$f" /E /XD __pycache__ /XF *.pyc | Out-Null
}
Copy-Item worker.py dist\
