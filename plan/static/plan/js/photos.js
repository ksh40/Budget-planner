(function () {
    var MAX_SIDE = 1600;
    var MAX_TOTAL = 4 * 1024 * 1024;

    async function shrink(file) {
        if (!/^image\/(jpeg|png|webp)$/.test(file.type)) return file;
        try {
            var img = await createImageBitmap(file, { imageOrientation: 'from-image' });
            var scale = Math.min(1, MAX_SIDE / Math.max(img.width, img.height));
            var canvas = document.createElement('canvas');
            canvas.width = Math.round(img.width * scale);
            canvas.height = Math.round(img.height * scale);
            canvas.getContext('2d').drawImage(img, 0, 0, canvas.width, canvas.height);
            var blob = await new Promise(function (done) {
                canvas.toBlob(done, file.type, 0.8);
            });
            if (!blob || blob.type !== file.type || blob.size >= file.size) return file;
            return new File([blob], file.name, { type: file.type });
        } catch (e) {
            return file; 
        }
    }

    document.addEventListener('change', async function (e) {
        var input = e.target;
        if (!input.matches('input[type="file"][name="photos"], input[type="file"][name="photo"], input[type="file"][name="image"]')) return;
        if (!input.files.length) return;

        var buttons = input.form ? input.form.querySelectorAll('[type="submit"]') : [];
        buttons.forEach(function (b) { b.disabled = true; });

        var box = new DataTransfer();
        var total = 0;
        for (var file of Array.from(input.files)) {
            var small = await shrink(file);
            total += small.size;
            box.items.add(small);
        }

        if (total > MAX_TOTAL) {
            input.value = '';
            alert('These photos are too large together (' + (total / 1048576).toFixed(1) +
                  ' MB). Choose fewer or smaller photos, up to 4 MB.');
        } else {
            input.files = box.files;
        }
        buttons.forEach(function (b) { b.disabled = false; });
    });
})();
