<!doctype html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Park Alanı | Otopark yönetimi</title><style>@@STIL@@</style></head>
<body><header><div class="logo"><b>P</b> Park Alanı</div><nav></nav><button id="backup">Yedek indir</button></header>
<main><p>SQLite açılıyor…</p></main>
<footer>Park Alanı &nbsp; / &nbsp; Örnek işletme verileri <span id="storage"></span><button id="reset">Örneği geri yükle</button></footer>
<dialog><div id="modal"></div></dialog><aside role="status" hidden></aside>
<script>@@SQLJS@@
</script><script>@@CHART@@
</script><script>
const wasm='@@WASM@@',seed='@@VERI@@',catalog=@@KATALOG@@;
@@UYGULAMA@@
</script></body></html>
