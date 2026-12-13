import { createClient } from "npm:@supabase/supabase-js@2";

// Public (no login): a staff member opens his one-time invite / reset link and picks his own password.
// The owner never sees the password. Only a sha256 hash of the token is stored.
const cors = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};
const out = (b: unknown, s = 200) => new Response(JSON.stringify(b), { status: s, headers: { ...cors, "Content-Type": "application/json" } });
const sha = async (t: string) => Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(t)))).map((b) => b.toString(16).padStart(2, "0")).join("");

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors });
  try {
    const body = await req.json().catch(() => ({}));
    const action = String(body.action || "");
    const token = String(body.token || "");
    if (!/^[A-Za-z0-9_-]{24,100}$/.test(token)) return out({ error: "bad_link" }, 400);
    const admin = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!, { auth: { persistSession: false, autoRefreshToken: false } });
    const h = await sha(token);
    const { data: inv, error: e0 } = await admin.from("pp_invites").select("*").eq("token_hash", h).maybeSingle();
    if (e0) return out({ error: "db: " + e0.message }, 500);
    if (!inv) return out({ error: "bad_link" }, 400);
    if (inv.used_at) return out({ error: "used" }, 400);
    if (new Date(inv.expires_at).getTime() < Date.now()) return out({ error: "expired" }, 400);
    const { data: st } = await admin.from("app_staff").select("email,name,active").eq("email", inv.email).maybeSingle();
    if (!st || !st.active) return out({ error: "inactive" }, 400);
    if ((inv.attempts || 0) >= 5) return out({ error: "locked" }, 400);
    const want = String(inv.email).split("@")[0];
    const phoneOk = (v: string) => {
      let d = String(v || "").replace(/\D/g, "").replace(/^00/, "");
      if (d === want) return true;
      d = d.replace(/^0+/, "");
      return d.length >= 7 && want.endsWith(d) && want.length - d.length <= 4;
    };
    const checkPhone = async () => {
      if (phoneOk(String(body.phone || ""))) return null;
      const n = (inv.attempts || 0) + 1;
      await admin.from("pp_invites").update({ attempts: n }).eq("token_hash", h);
      return out({ error: n >= 5 ? "locked" : "wrong_phone", left: Math.max(0, 5 - n) }, 400);
    };

    if (action === "info") return out({ ok: true, name: st.name, kind: inv.kind });
    if (action === "check") { const bad = await checkPhone(); return bad || out({ ok: true }); }

    if (action === "claim") {
      const bad = await checkPhone(); if (bad) return bad;
      const password = String(body.password || "");
      if (password.length < 8) return out({ error: "short_password" }, 400);
      let user = null;
      for (let page = 1; page <= 20 && !user; page++) {
        const { data, error } = await admin.auth.admin.listUsers({ page, perPage: 200 });
        if (error) throw error;
        user = data.users.find((x) => (x.email || "").toLowerCase() === inv.email) || null;
        if (data.users.length < 200) break;
      }
      if (user) {
        const { error } = await admin.auth.admin.updateUserById(user.id, { password, email_confirm: true });
        if (error) return out({ error: error.message }, 400);
      } else {
        const { error } = await admin.auth.admin.createUser({ email: inv.email, password, email_confirm: true });
        if (error) return out({ error: error.message }, 400);
      }
      await admin.from("pp_invites").update({ used_at: new Date().toISOString(), claim_ua: String(body.ua || "").slice(0, 200) }).eq("token_hash", h);
      await admin.from("pp_invites").delete().eq("email", inv.email).is("used_at", null);
      await admin.from("pp_pw_requests").delete().eq("email", inv.email);
      await admin.from("app_staff").update({ accepted_at: new Date().toISOString() }).eq("email", inv.email);
      const dev = String(body.device || "").slice(0, 80);
      if (dev) await admin.from("pp_devices").upsert({ email: inv.email, device: dev, ua: String(body.ua || "").slice(0, 200), status: "ok", decided_at: new Date().toISOString() }, { onConflict: "email,device" });
      return out({ ok: true, email: inv.email });
    }
    return out({ error: "unknown_action" }, 400);
  } catch (e) {
    return out({ error: String((e as Error)?.message || e) }, 500);
  }
});
