// pp-push — V329: phone notifications for installation appointments (Petra Quotes)
// modes: init (create/return public key) · cron (send due reminders; x-cron secret) · act (snooze/done from the notification; HMAC token) · testme (send a test to the caller's own phones; user JWT) · test (x-cron + raw subscription) · watest (V336: WhatsApp test via CallMeBot; user JWT)
import webpush from "npm:web-push@3.6.7";

const URL_ = Deno.env.get("SUPABASE_URL")!;
const SRK = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
const CORS = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "authorization, apikey, content-type, x-cron", "Access-Control-Allow-Methods": "POST, OPTIONS" };
const J = (o: unknown, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { ...CORS, "Content-Type": "application/json" } });
const db = (p: string, init: RequestInit = {}) => fetch(URL_ + "/rest/v1/" + p, { ...init, headers: { apikey: SRK, Authorization: "Bearer " + SRK, "Content-Type": "application/json", Prefer: "return=representation", ...(init.headers || {}) } }).then(async r => { const t = await r.text(); if (!r.ok) throw new Error(r.status + " " + t); return t ? JSON.parse(t) : null; });
const b64u = (b: ArrayBuffer | Uint8Array) => btoa(String.fromCharCode(...new Uint8Array(b))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const unb64u = (s: string) => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((s.length + 3) % 4)), c => c.charCodeAt(0));

let KEYS: Record<string, string> | null = null;
async function keys() {
  if (KEYS) return KEYS;
  const rows: { k: string; v: string }[] = await db("pp_push_keys?select=k,v");
  const m: Record<string, string> = Object.fromEntries(rows.map(r => [r.k, r.v]));
  if (!m.pub || !m.priv) {
    const kp = await crypto.subtle.generateKey({ name: "ECDSA", namedCurve: "P-256" }, true, ["sign", "verify"]);
    const jwk = await crypto.subtle.exportKey("jwk", kp.privateKey);
    const raw = new Uint8Array([4, ...unb64u(jwk.x!), ...unb64u(jwk.y!)]);
    m.pub = b64u(raw); m.priv = jwk.d!;
    await db("pp_push_keys", { method: "POST", headers: { Prefer: "resolution=ignore-duplicates" }, body: JSON.stringify([{ k: "pub", v: m.pub }, { k: "priv", v: m.priv }]) });
    const again: { k: string; v: string }[] = await db("pp_push_keys?select=k,v"); // another call may have won the race
    Object.assign(m, Object.fromEntries(again.map(r => [r.k, r.v])));
  }
  webpush.setVapidDetails("mailto:info@petrapowerstore.com", m.pub, m.priv);
  return (KEYS = m);
}
async function tok(id: string) {
  const k = await crypto.subtle.importKey("raw", new TextEncoder().encode((await keys()).cron), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return b64u(await crypto.subtle.sign("HMAC", k, new TextEncoder().encode(id))).slice(0, 32);
}
type Sub = { endpoint: string; p256dh: string; auth: string };
async function send(s: Sub, payload: unknown) {
  try { await webpush.sendNotification({ endpoint: s.endpoint, keys: { p256dh: s.p256dh, auth: s.auth } }, JSON.stringify(payload), { TTL: 3600, urgency: "high" }); return "ok"; }
  catch (e) { const x = e as { statusCode?: number; body?: string; message?: string }; const c = x.statusCode; const why = (c || "") + " " + String(x.body || x.message || "").slice(0, 160) + " @" + new URL(s.endpoint).host; console.log("push fail", why); if (c === 410) { await db("pp_push_subs?endpoint=eq." + encodeURIComponent(s.endpoint), { method: "DELETE" }); return "gone " + why; } return "err " + why; }
}
async function wa(w: { phone: string; apikey: string }, text: string) {
  try { const r = await fetch("https://api.callmebot.com/whatsapp.php?phone=" + encodeURIComponent(w.phone) + "&apikey=" + encodeURIComponent(w.apikey) + "&text=" + encodeURIComponent(text)); const t = (await r.text()).replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").trim(); return (r.ok && !/error|invalid|wrong|blocked/i.test(t) ? "ok " : "err ") + t.slice(0, 140); }
  catch (e) { return "err " + (e as Error).message; }
}
const hm = (t: string) => new Date(t).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", timeZone: "Asia/Beirut" });

Deno.serve(async req => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: CORS });
  try {
    const body = await req.json().catch(() => ({}));
    const K = await keys();
    if (body.mode === "init") return J({ pub: K.pub });

    if (body.mode === "cron" || body.mode === "test") {
      if (req.headers.get("x-cron") !== K.cron) return J({ error: "forbidden" }, 403);
      if (body.mode === "test") return J({ r: await send(body.sub, { t: "test", title: "Petra Quotes", body: "test" }) });
      const now = Date.now();
      const rows: any[] = await db("pp_installs?select=*&status=eq.planned&order=at.asc&limit=100");
      const due = rows.filter(r => { const d = new Date(r.snooze_until || r.at).getTime(); return d <= now && d > now - 2 * 864e5 && (!r.notified_at || new Date(r.notified_at).getTime() < d); });
      const out: unknown[] = [];
      for (const r of due) {
        const to = (r.assignee_email || r.created_by || "").toLowerCase();
        const subs: Sub[] = to ? await db("pp_push_subs?select=endpoint,p256dh,auth&email=eq." + encodeURIComponent(to)) : [];
        const p = { t: "inst", id: r.id, tok: await tok(r.id), title: "🔧 عندك موعد تركيب مع " + (r.customer || "زبون") + (r.place ? " · " + r.place : ""), body: ["⏰ " + hm(r.at), r.number, r.note].filter(Boolean).join(" · ") };
        const res = [];
        for (const s of subs) res.push(await send(s, p));
        /* V336: WhatsApp reminder through CallMeBot (personal free API) for whoever set it up */
        const wb: { phone: string; apikey: string }[] = to ? await db("pp_wa_bot?select=phone,apikey&email=eq." + encodeURIComponent(to)) : [];
        for (const w of wb) res.push("wa " + await wa(w, "🔧 *عندك موعد تركيب* مع " + (r.customer || "زبون") + (r.place ? " · " + r.place : "") + "\n⏰ " + hm(r.at) + (r.number ? " · " + r.number : "") + (r.note ? "\n📝 " + r.note : "") + "\nhttps://petrapowerstore.com/q/#ins=" + r.id));
        await db("pp_installs?id=eq." + r.id, { method: "PATCH", body: JSON.stringify({ notified_at: new Date().toISOString() }) });
        out.push({ id: r.id, to, sent: res });
      }
      return J({ due: due.length, out });
    }

    if (body.mode === "act") {
      if (!body.id || body.tok !== await tok(String(body.id))) return J({ error: "forbidden" }, 403);
      const b = body.act === "done" ? { status: "done", done_at: new Date().toISOString(), done_by: "🔔", snooze_until: null }
        : { snooze_until: new Date(Date.now() + (body.act === "snz60" ? 60 : 30) * 6e4).toISOString() };
      await db("pp_installs?id=eq." + encodeURIComponent(body.id) + "&status=eq.planned", { method: "PATCH", body: JSON.stringify(b) });
      return J({ ok: true });
    }

    if (body.mode === "testme") {
      const u = await fetch(URL_ + "/auth/v1/user", { headers: { apikey: SRK, Authorization: req.headers.get("authorization") || "" } });
      if (!u.ok) return J({ error: "login" }, 401);
      const email = String((await u.json()).email || "").toLowerCase();
      const subs: Sub[] = await db("pp_push_subs?select=endpoint,p256dh,auth&email=eq." + encodeURIComponent(email));
      const res = [];
      for (const s of subs) res.push(await send(s, { t: "test", title: "🔔 Petra Quotes", body: "الإشعارات شغّالة ✓" }));
      return J({ phones: subs.length, res });
    }
    if (body.mode === "watest") {
      const u = await fetch(URL_ + "/auth/v1/user", { headers: { apikey: SRK, Authorization: req.headers.get("authorization") || "" } });
      if (!u.ok) return J({ error: "login" }, 401);
      const email = String((await u.json()).email || "").toLowerCase();
      const wb: { phone: string; apikey: string }[] = await db("pp_wa_bot?select=phone,apikey&email=eq." + encodeURIComponent(email));
      if (!wb.length) return J({ r: "none" });
      return J({ r: await wa(wb[0], "🔔 *Petra Quotes*\nتذكير الواتساب شغّال ✓") });
    }
    return J({ error: "mode" }, 400);
  } catch (e) { return J({ error: (e as Error).message }, 500); }
});
