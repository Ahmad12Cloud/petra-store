// pp-push — installation reminders for Petra Quotes.
// V329 web push · V338 Telegram bot (replaces CallMeBot): reminder with buttons ⏰½h / ⏰1h / ✅ done that update the app.
// modes: init · cron (x-cron) · act (HMAC tok, from web-push buttons) · testme (JWT) · test (x-cron) ·
//        tgsetup (admin JWT + token) · tglink (JWT → t.me deep link) · tgtest (JWT) · Telegram webhook (?tg=1 + secret header)
import webpush from "npm:web-push@3.6.7";

const URL_ = Deno.env.get("SUPABASE_URL")!;
const SRK = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
const FN = URL_ + "/functions/v1/pp-push";
const CORS = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "authorization, apikey, content-type, x-cron", "Access-Control-Allow-Methods": "POST, OPTIONS" };
const J = (o: unknown, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { ...CORS, "Content-Type": "application/json" } });
const db = (p: string, init: RequestInit = {}) => fetch(URL_ + "/rest/v1/" + p, { ...init, headers: { apikey: SRK, Authorization: "Bearer " + SRK, "Content-Type": "application/json", Prefer: "return=representation", ...(init.headers || {}) } }).then(async r => { const t = await r.text(); if (!r.ok) throw new Error(r.status + " " + t); return t ? JSON.parse(t) : null; });
const b64u = (b: ArrayBuffer | Uint8Array) => btoa(String.fromCharCode(...new Uint8Array(b))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const unb64u = (s: string) => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((s.length + 3) % 4)), c => c.charCodeAt(0));
const setKey = (k: string, v: string) => db("pp_push_keys?on_conflict=k", { method: "POST", headers: { Prefer: "resolution=merge-duplicates" }, body: JSON.stringify({ k, v }) });

let KEYS: Record<string, string> | null = null;
async function keys(fresh = false) {
  if (KEYS && !fresh) return KEYS;
  const rows: { k: string; v: string }[] = await db("pp_push_keys?select=k,v");
  const m: Record<string, string> = Object.fromEntries(rows.map(r => [r.k, r.v]));
  if (!m.pub || !m.priv) {
    const kp = await crypto.subtle.generateKey({ name: "ECDSA", namedCurve: "P-256" }, true, ["sign", "verify"]);
    const jwk = await crypto.subtle.exportKey("jwk", kp.privateKey);
    m.pub = b64u(new Uint8Array([4, ...unb64u(jwk.x!), ...unb64u(jwk.y!)])); m.priv = jwk.d!;
    await db("pp_push_keys", { method: "POST", headers: { Prefer: "resolution=ignore-duplicates" }, body: JSON.stringify([{ k: "pub", v: m.pub }, { k: "priv", v: m.priv }]) });
    Object.assign(m, Object.fromEntries(((await db("pp_push_keys?select=k,v")) as { k: string; v: string }[]).map(r => [r.k, r.v])));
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
  catch (e) { const x = e as { statusCode?: number; body?: string; message?: string }; const c = x.statusCode; const why = (c || "") + " " + String(x.body || x.message || "").slice(0, 160); if (c === 410) { await db("pp_push_subs?endpoint=eq." + encodeURIComponent(s.endpoint), { method: "DELETE" }); return "gone " + why; } return "err " + why; }
}
const hm = (t: string) => new Date(t).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", timeZone: "Asia/Beirut" });
const esc = (s: string) => String(s || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

/* ---------- Telegram ---------- */
async function tg(method: string, body: unknown) {
  const K = await keys(); if (!K.tg) return { ok: false, description: "no bot" };
  const r = await fetch("https://api.telegram.org/bot" + K.tg + "/" + method, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  return await r.json();
}
/* V342: every message in the user's own language (app language saved on link, else Telegram's language) */
const TX: Record<string, Record<string, string>> = {
  ar: { has: "عندك موعد تركيب", with: "مع", cust: "زبون", s30: "⏰ بعد ½ ساعة", s60: "⏰ بعد ساعة", done: "✅ تم التركيب", open: "📄 افتح بالتطبيق", linked: "✅ تم ربط تيليغرام مع Petra Quotes.\nرح توصلك هون تذكيرات مواعيد التركيب.", expired: "⚠️ رابط الربط انتهى. ارجع على التطبيق ← 🔧 التركيبات ← «ربط تيليغرام».", hello: "👋 هيدا بوت تذكيرات Petra Power Energy.\nللربط: افتح Petra Quotes ← 🔧 التركيبات ← «ربط تيليغرام».", deny: "مش مسموح", already: "✅ مسجّل «تم» من قبل", cancelled: "انلغى", doneMsg: "✅ تم التركيب — انسجّل بالتطبيق", remind: "⏰ رح ذكّرك بعد ", h1: "ساعة", h05: "½ ساعة", test: "🔔 Petra Quotes\nتذكيرات تيليغرام شغّالة ✓" },
  en: { has: "Installation appointment", with: "with", cust: "customer", s30: "⏰ In ½ hour", s60: "⏰ In 1 hour", done: "✅ Installed", open: "📄 Open in the app", linked: "✅ Telegram is linked to Petra Quotes.\nInstallation reminders will arrive here.", expired: "⚠️ This link has expired. Go back to the app → 🔧 Installations → «Link Telegram».", hello: "👋 This is the Petra Power Energy reminder bot.\nTo link: open Petra Quotes → 🔧 Installations → «Link Telegram».", deny: "Not allowed", already: "✅ Already marked as installed", cancelled: "Cancelled", doneMsg: "✅ Installed — saved in the app", remind: "⏰ I'll remind you in ", h1: "1 hour", h05: "½ hour", test: "🔔 Petra Quotes\nTelegram reminders are working ✓" } };
const L = (l?: string | null) => TX[l === "en" ? "en" : "ar"];
const instText = (r: any, l?: string | null) => { const t = L(l); return "🔧 <b>" + t.has + "</b> " + t.with + " " + esc(r.customer || t.cust) + (r.place ? " · " + esc(r.place) : "") + "\n⏰ " + hm(r.at) + (r.number ? " · " + esc(r.number) : "") + (r.note ? "\n📝 " + esc(r.note) : ""); };
const instKb = (id: string, l?: string | null) => { const t = L(l); return { inline_keyboard: [[{ text: t.s30, callback_data: "snz30:" + id }, { text: t.s60, callback_data: "snz60:" + id }], [{ text: t.done, callback_data: "done:" + id }], [{ text: t.open, url: "https://petrapowerstore.com/q/#ins=" + id }]] }; };
async function userEmail(req: Request) {
  const u = await fetch(URL_ + "/auth/v1/user", { headers: { apikey: SRK, Authorization: req.headers.get("authorization") || "" } });
  return u.ok ? String((await u.json()).email || "").toLowerCase() : "";
}
async function isAdmin(email: string) { const a = await db("app_admins?select=email&email=ilike." + encodeURIComponent(email)); return !!(a && a.length); }
/* V402: owner settings need the second step too — ask the database with the caller's own token (is_admin() requires aal2) */
async function callerIsAdmin(req: Request) {
  const r = await fetch(URL_ + "/rest/v1/rpc/is_admin", { method: "POST", headers: { apikey: SRK, Authorization: req.headers.get("authorization") || "", "Content-Type": "application/json" }, body: "{}" });
  return r.ok && (await r.json()) === true;
}

async function webhook(req: Request) {
  const K = await keys();
  if (!K.tgsec || req.headers.get("x-telegram-bot-api-secret-token") !== K.tgsec) return new Response("forbidden", { status: 403 });
  const u = await req.json().catch(() => ({}));
  if (u.message && typeof u.message.text === "string") {
    const chat = u.message.chat.id, m = u.message.text.match(/^\/start\s+(\w+)/);
    if (m) {
      const c: { email: string; created_at: string; lang: string | null }[] = await db("pp_tg_codes?select=email,created_at,lang&code=eq." + m[1]);
      const lang = (c[0]?.lang) || (String(u.message.from?.language_code || "").startsWith("ar") ? "ar" : "en");
      if (c.length && Date.now() - new Date(c[0].created_at).getTime() < 30 * 6e4) {
        await db("pp_tg_link?on_conflict=email", { method: "POST", headers: { Prefer: "resolution=merge-duplicates" }, body: JSON.stringify({ email: c[0].email, chat_id: chat, lang, tg_name: [u.message.from?.first_name, u.message.from?.last_name].filter(Boolean).join(" "), linked_at: new Date().toISOString() }) });
        await db("pp_tg_codes?code=eq." + m[1], { method: "DELETE" });
        await tg("sendMessage", { chat_id: chat, text: L(lang).linked });
      } else await tg("sendMessage", { chat_id: chat, text: L(lang).expired });
    } else await tg("sendMessage", { chat_id: chat, text: L(String(u.message.from?.language_code || "").startsWith("ar") ? "ar" : "en").hello });
  }
  if (u.callback_query) {
    const q = u.callback_query, [act, id] = String(q.data || "").split(":"), chat = q.message?.chat?.id;
    const link: { email: string; lang: string | null }[] = await db("pp_tg_link?select=email,lang&chat_id=eq." + chat);
    const t = L(link[0]?.lang);
    const rows: any[] = id ? await db("pp_installs?select=*&id=eq." + encodeURIComponent(id)) : [];
    const r = rows[0], who = link[0]?.email || "";
    const allowed = r && who && (who === (r.assignee_email || "").toLowerCase() || who === (r.created_by || "").toLowerCase() || await isAdmin(who));
    if (!allowed) { await tg("answerCallbackQuery", { callback_query_id: q.id, text: t.deny }); return new Response("ok"); }
    if (r.status !== "planned") { await tg("answerCallbackQuery", { callback_query_id: q.id, text: r.status === "done" ? t.already : t.cancelled }); return new Response("ok"); }
    const now = new Date().toISOString();
    const b = act === "done" ? { status: "done", done_at: now, done_by: "تيليغرام", snooze_until: null } : { snooze_until: new Date(Date.now() + (act === "snz60" ? 60 : 30) * 6e4).toISOString() };
    await db("pp_installs?id=eq." + encodeURIComponent(id) + "&status=eq.planned", { method: "PATCH", body: JSON.stringify(b) });
    const msg = act === "done" ? t.doneMsg : t.remind + (act === "snz60" ? t.h1 : t.h05) + " (" + hm((b as any).snooze_until) + ")";
    await tg("answerCallbackQuery", { callback_query_id: q.id, text: msg });
    await tg("editMessageText", { chat_id: chat, message_id: q.message.message_id, parse_mode: "HTML", text: instText(r, link[0]?.lang) + "\n\n" + msg, reply_markup: act === "done" ? { inline_keyboard: [[{ text: t.open, url: "https://petrapowerstore.com/q/#ins=" + id }]] } : undefined });
  }
  return new Response("ok");
}

Deno.serve(async req => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: CORS });
  try {
    if (new URL(req.url).searchParams.get("tg") === "1") return await webhook(req);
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
        const res: string[] = [];
        const subs: Sub[] = to ? await db("pp_push_subs?select=endpoint,p256dh,auth&email=eq." + encodeURIComponent(to)) : [];
        const p = { t: "inst", id: r.id, tok: await tok(r.id), title: "🔧 عندك موعد تركيب مع " + (r.customer || "زبون") + (r.place ? " · " + r.place : ""), body: ["⏰ " + hm(r.at), r.number, r.note].filter(Boolean).join(" · ") };
        for (const s of subs) res.push(await send(s, p));
        const links: { chat_id: number; lang: string | null }[] = to ? await db("pp_tg_link?select=chat_id,lang&email=eq." + encodeURIComponent(to)) : [];
        for (const l of links) { const t = await tg("sendMessage", { chat_id: l.chat_id, parse_mode: "HTML", text: instText(r, l.lang), reply_markup: instKb(r.id, l.lang) }); res.push("tg " + (t.ok ? "ok" : t.description)); }
        await db("pp_installs?id=eq." + r.id, { method: "PATCH", body: JSON.stringify({ notified_at: new Date().toISOString() }) });
        out.push({ id: r.id, to, sent: res });
      }
      return J({ due: due.length, out });
    }

    if (body.mode === "act") {
      if (!body.id || body.tok !== await tok(String(body.id))) return J({ error: "forbidden" }, 403);
      const b = body.act === "done" ? { status: "done", done_at: new Date().toISOString(), done_by: "🔔", snooze_until: null } : { snooze_until: new Date(Date.now() + (body.act === "snz60" ? 60 : 30) * 6e4).toISOString() };
      await db("pp_installs?id=eq." + encodeURIComponent(body.id) + "&status=eq.planned", { method: "PATCH", body: JSON.stringify(b) });
      return J({ ok: true });
    }

    const email = await userEmail(req);
    if (!email) return J({ error: "login" }, 401);

    if (body.mode === "testme") {
      const subs: Sub[] = await db("pp_push_subs?select=endpoint,p256dh,auth&email=eq." + encodeURIComponent(email));
      const res = []; for (const s of subs) res.push(await send(s, { t: "test", title: "🔔 Petra Quotes", body: "الإشعارات شغّالة ✓" }));
      return J({ phones: subs.length, res });
    }
    if (body.mode === "tgsetup") {
      if (!(await callerIsAdmin(req))) return J({ error: "owner only" }, 403);
      const token = String(body.token || "").trim();
      if (!/^\d+:[\w-]{30,}$/.test(token)) return J({ error: "token" }, 400);
      const me = await (await fetch("https://api.telegram.org/bot" + token + "/getMe")).json();
      if (!me.ok) return J({ error: "telegram: " + me.description }, 400);
      const sec = b64u(crypto.getRandomValues(new Uint8Array(24)));
      await setKey("tg", token); await setKey("tgsec", sec); await setKey("tgname", me.result.username); await keys(true);
      const wh = await tg("setWebhook", { url: FN + "?tg=1", secret_token: sec, allowed_updates: ["message", "callback_query"] });
      return J({ ok: wh.ok, bot: me.result.username, webhook: wh.description });
    }
    if (body.mode === "tglink") {
      if (!K.tgname) return J({ error: "no bot" }, 400);
      const code = b64u(crypto.getRandomValues(new Uint8Array(12))).replace(/[-_]/g, "x");
      await db("pp_tg_codes", { method: "POST", body: JSON.stringify({ code, email, lang: body.lang === "en" ? "en" : "ar" }) });
      return J({ url: "https://t.me/" + K.tgname + "?start=" + code });
    }
    if (body.mode === "tgtest") {
      const links: { chat_id: number; lang: string | null }[] = await db("pp_tg_link?select=chat_id,lang&email=eq." + encodeURIComponent(email));
      if (!links.length) return J({ r: "none" });
      const t = await tg("sendMessage", { chat_id: links[0].chat_id, text: L(links[0].lang).test });
      return J({ r: t.ok ? "ok" : t.description });
    }
    return J({ error: "mode" }, 400);
  } catch (e) { return J({ error: (e as Error).message }, 500); }
});
