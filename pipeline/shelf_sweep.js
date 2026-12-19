// Read every offer on every noon product page we publish.
//
// Run inside the cloud browser on a noon tab, with the lease's session:
//   tools cloud_browser execute-js --lease-id <L> --tab-id 1 --background \
//     --script "$(cat pipeline/shelf_sweep.js)"
// then poll with --collect-handle until status is done, save .result to a file
// and pass it to pipeline/shelf.py --write.
//
// The product page is a shelf: one product code with several sellers, each with
// its own price. sale_price is the number the offers drawer shows, so it is the
// price a buyer sees; price is the seller's list price. is_returnable is the
// store's own statement about returns, and offer_code is what makes the ?o=
// link open this exact offer.

const pr = await fetch("https://raw.githubusercontent.com/ahmadkingaa888-cyber/nasihat-tech/main/data/phones.json", { cache: "no-store" });
const d = await pr.json();
const items = [];
for (const k in d) {
  for (const o of (d[k].offers || [])) {
    const u = o.product_url || "";
    if (u.includes("noon.com")) items.push({ slug: k, url: u });
  }
}
const out = [];
for (const item of items) {
  try {
    const r = await fetch(item.url, { credentials: "include" });
    const t = await r.text();
    const doc = new DOMParser().parseFromString(t, "text/html");
    let sel = null;
    for (const s of doc.querySelectorAll('script[type="application/ld+json"]')) {
      let j = null;
      try { j = JSON.parse(s.textContent); } catch (e) { continue; }
      for (const x of (Array.isArray(j) ? j : [j])) {
        if (x && x["@type"] === "Product" && x.offers) {
          sel = { price: x.offers.price, seller: (x.offers.seller || {}).name, avail: x.offers.availability, sku: x.sku };
        }
      }
    }
    const pageSku = sel && sel.sku ? sel.sku : null;
    const parts = t.split('offer_code:"');
    const seen = {}, offers = [];
    for (let i = 1; i < parts.length; i++) {
      const p = parts[i];
      const code = p.slice(0, 16);
      if (!/^[0-9a-f]{16}$/.test(code)) continue;
      const sku = (p.match(/sku_config:"([^"]+)"/) || [])[1] || null;
      const priceM = p.match(/price:([0-9.]+)/);
      const saleM = p.match(/sale_price:([0-9.]+|null)/);
      const stockM = p.match(/stock:(\d+)/);
      const sellerM = p.match(/store_name:"([^"]+)"/);
      const retM = p.match(/is_returnable:(!0|!1)/);
      if (!priceM || !sellerM || !sku) continue;
      if (pageSku && sku !== pageSku && !sku.startsWith(pageSku)) continue;
      if (seen[code]) continue;
      seen[code] = 1;
      const list = parseFloat(priceM[1]);
      const sale = (saleM && saleM[1] !== "null") ? parseFloat(saleM[1]) : null;
      offers.push({
        code, seller: sellerM[1], list, eff: (sale !== null ? sale : list),
        stock: stockM ? parseInt(stockM[1]) : null,
        ret: retM ? (retM[1] === "!0") : null, sku,
      });
    }
    out.push({ slug: item.slug, url: item.url, status: r.status, pageSku, n: offers.length, offers, sel });
  } catch (e) {
    out.push({ slug: item.slug, url: item.url, err: String(e) });
  }
  await new Promise(r => setTimeout(r, 200));
}
return JSON.stringify(out);
