
import { useState } from "react";
import {
  ShieldCheck,
  Loader2,
  AlertCircle,
  Workflow,
  ArrowRight,
  LockKeyhole,
} from "lucide-react";
import { api, setAuthToken } from "../services/api";

export default function Auth({ onAuthenticated }) {
  const [mode, setMode] = useState("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const submit = async (event) => {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const result =
        mode === "login"
          ? await api.login(email, password)
          : await api.register(email, password);
      setAuthToken(result.access_token);
      onAuthenticated(result.user);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <main className="relative grid min-h-screen place-items-center overflow-hidden bg-[#f5f6f2] px-5 py-12 text-[#263329]">
      {/* Background details */}
      <div className="pointer-events-none absolute inset-0">
        <div className="absolute left-0 top-0 h-[380px] w-[380px] rounded-full bg-[#e6ede4] opacity-50 blur-[100px]" />
        <div className="absolute bottom-0 right-0 h-[350px] w-[350px] rounded-full bg-[#e9ede5] opacity-60 blur-[100px]" />
        <div className="absolute inset-0 opacity-[0.23]" style={{
          backgroundImage: "radial-gradient(#9ba99a 0.7px, transparent 0.7px)",
          backgroundSize: "24px 24px",
        }} />
      </div>

      <div className="relative z-10 w-full max-w-[430px]">
        {/* Brand */}
        <div className="mb-9 flex items-center justify-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#294535] text-white shadow-sm">
            <Workflow size={22} strokeWidth={1.8} />
          </div>
          <div>
            <h1 className="text-[21px] font-semibold tracking-[-0.9px] text-[#263329]">
              WebIntent<span className="font-normal text-[#71917a]">OS</span>
            </h1>
            <p className="mt-0.5 text-[9px] font-semibold tracking-[2px] text-[#89948a]">
              EXECUTION PLATFORM
            </p>
          </div>
        </div>

        {/* Authentication panel */}
        <form
          onSubmit={submit}
          className="rounded-xl border border-[#e2e7df] bg-white px-7 py-8 shadow-[0_12px_45px_rgba(35,55,39,0.06)] sm:px-9 sm:py-9"
        >
          <div className="mb-7 flex items-center justify-between">
            <span className="text-[10px] font-semibold uppercase tracking-[1.5px] text-[#829083]">
              Secure access
            </span>
            <div className="flex items-center gap-1.5 text-[10px] font-medium text-[#63816a]">
              <LockKeyhole size={13} />
              Protected session
            </div>
          </div>

          <h2 className="text-[26px] font-semibold tracking-[-1px] text-[#253229]">
            {mode === "login" ? "Welcome back" : "Create your account"}
          </h2>

          <p className="mt-2 text-[13px] leading-relaxed text-[#858e84]">
            {mode === "login"
              ? "Sign in to access your execution workspace."
              : "Set up your account to start managing workflows."}
          </p>

          {/* Email */}
          <div className="mt-7">
            <label
              htmlFor="auth-email"
              className="mb-2 block text-[11px] font-semibold text-[#48554a]"
            >
              Email address
            </label>
            <input
              id="auth-email"
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
              className="h-12 w-full rounded-lg border border-[#dfe5dc] bg-[#fcfdfb] px-3.5 text-[13px] text-[#29372c] outline-none transition-all placeholder:text-[#b0b7ae] hover:border-[#c4d0c2] focus:border-[#66856c] focus:ring-2 focus:ring-[#66856c]/10"
            />
          </div>

          {/* Password */}
          <div className="mt-5">
            <div className="mb-2 flex items-center justify-between">
              <label
                htmlFor="auth-password"
                className="text-[11px] font-semibold text-[#48554a]"
              >
                Password
              </label>
              {mode === "register" && (
                <span className="text-[10px] text-[#939b91]">
                  Minimum 12 characters
                </span>
              )}
            </div>
            <input
              id="auth-password"
              type="password"
              required
              minLength={mode === "register" ? 12 : 1}
              maxLength={128}
              autoComplete={
                mode === "login" ? "current-password" : "new-password"
              }
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter your password"
              className="h-12 w-full rounded-lg border border-[#dfe5dc] bg-[#fcfdfb] px-3.5 text-[13px] text-[#29372c] outline-none transition-all placeholder:text-[#b0b7ae] hover:border-[#c4d0c2] focus:border-[#66856c] focus:ring-2 focus:ring-[#66856c]/10"
            />
          </div>

          {/* Error */}
          {error && (
            <div className="mt-5 flex items-start gap-2.5 rounded-lg border border-[#f0dcd6] bg-[#fff8f6] p-3 text-[12px] text-[#a45343]">
              <AlertCircle size={16} className="mt-0.5 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {/* Submit */}
          <button
            disabled={busy}
            className="mt-7 flex h-12 w-full items-center justify-center gap-2 rounded-lg bg-[#294535] text-[13px] font-semibold text-white transition-all hover:bg-[#365a42] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#66856c] disabled:cursor-not-allowed disabled:opacity-50"
          >
            {busy ? (
              <Loader2 className="animate-spin" size={17} />
            ) : (
              <ShieldCheck size={17} />
            )}
            {busy
              ? "Please wait..."
              : mode === "login"
                ? "Sign in to workspace"
                : "Create account"}
            {!busy && <ArrowRight size={15} className="ml-auto mr-1" />}
          </button>

          {/* Mode switch */}
          <div className="mt-6 border-t border-[#edf0eb] pt-5 text-center">
            <p className="text-[12px] text-[#929a90]">
              {mode === "login"
                ? "New to WebIntentOS?"
                : "Already have an account?"}
              <button
                type="button"
                onClick={() => {
                  setMode(mode === "login" ? "register" : "login");
                  setError("");
                }}
                className="ml-1.5 font-semibold text-[#42664b] transition-colors hover:text-[#294535]"
              >
                {mode === "login" ? "Create an account" : "Sign in"}
              </button>
            </p>
          </div>
        </form>

        {/* Footer */}
        <div className="mt-7 flex items-center justify-center gap-2 text-[10px] text-[#929b91]">
          <ShieldCheck size={13} />
          <span>Secure execution workspace</span>
          <span className="mx-1 text-[#c2c9bf]">·</span>
          <span>WebIntentOS</span>
        </div>
      </div>
    </main>
  );
}
