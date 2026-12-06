import { useState } from "react";
import { ShieldCheck, Loader2, AlertCircle, Workflow } from "lucide-react";
import { api, setAuthToken } from "../services/api";

export default function Auth({ onAuthenticated }) {
  const [mode, setMode] = useState("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const submit = async (event) => {
    event.preventDefault();
    setBusy(true); setError("");
    try {
      const result = mode === "login"
        ? await api.login(email, password)
        : await api.register(email, password);
      setAuthToken(result.access_token);
      onAuthenticated(result.user);
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  };

  return (
    <main className="min-h-screen grid place-items-center bg-[#0b0d14] px-5 text-white">
      <form onSubmit={submit} className="w-full max-w-md rounded-2xl border border-[#292d3b] bg-[#10131b] p-8 shadow-2xl">
        <div className="mb-7 flex items-center gap-3">
          <div className="grid h-11 w-11 place-items-center rounded-xl bg-violet-500/15 text-violet-300"><Workflow size={22}/></div>
          <div><h1 className="text-lg font-semibold">WebIntentOS</h1><p className="text-xs text-slate-500">SECURE EXECUTION WORKSPACE</p></div>
        </div>
        <h2 className="text-2xl font-semibold">{mode === "login" ? "Welcome back" : "Create your workspace account"}</h2>
        <p className="mt-2 text-sm text-slate-400">Sign in to plan, approve and monitor workflows.</p>
        <label className="mt-6 block text-xs text-slate-400">Email</label>
        <input type="email" required autoComplete="email" value={email} onChange={e => setEmail(e.target.value)} className="mt-2 w-full rounded-lg border border-[#303444] bg-[#0b0d14] px-3 py-3 text-sm outline-none focus:border-violet-500"/>
        <label className="mt-4 block text-xs text-slate-400">Password {mode === "register" && <span>(at least 12 characters)</span>}</label>
        <input type="password" required minLength={mode === "register" ? 12 : 1} maxLength={128} autoComplete={mode === "login" ? "current-password" : "new-password"} value={password} onChange={e => setPassword(e.target.value)} className="mt-2 w-full rounded-lg border border-[#303444] bg-[#0b0d14] px-3 py-3 text-sm outline-none focus:border-violet-500"/>
        {error && <p className="mt-4 flex items-center gap-2 text-sm text-red-300"><AlertCircle size={15}/>{error}</p>}
        <button disabled={busy} className="mt-6 flex w-full items-center justify-center gap-2 rounded-lg bg-violet-600 py-3 text-sm font-semibold disabled:opacity-50">{busy ? <Loader2 className="animate-spin" size={16}/> : <ShieldCheck size={16}/>} {mode === "login" ? "Sign in" : "Create account"}</button>
        <button type="button" onClick={() => { setMode(mode === "login" ? "register" : "login"); setError(""); }} className="mt-4 w-full text-center text-xs text-slate-400 hover:text-white">{mode === "login" ? "New here? Create an account" : "Already registered? Sign in"}</button>
      </form>
    </main>
  );
}
