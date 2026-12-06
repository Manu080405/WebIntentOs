
import { useEffect, useState } from "react";
import {
  CreditCard,
  MessageSquare,
  Lock,
  CheckCircle2,
  AlertCircle,
  Loader2,
} from "lucide-react";
import { api } from "../services/api";

export default function Integrations() {
  const [status, setStatus] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;

    api.getIntegrationStatus()
      .then((result) => {
        if (active) setStatus(result);
      })
      .catch((err) => {
        if (active) setError(err.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  const cards = [
    {
      name: "Razorpay",
      description:
        "Read Razorpay Test Mode payment attempts and investigate failed payments.",
      icon: CreditCard,
      configured: Boolean(status?.razorpay?.configured),
      detail: status?.razorpay?.configured
        ? "Test Mode credentials configured"
        : "Set RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET in the backend",
    },
    {
      name: "Slack",
      description:
        "Prepare Slack notification drafts. Sending remains a separate, explicitly approved action.",
      icon: MessageSquare,
      configured: Boolean(status?.slack?.configured),
      detail: status?.slack?.configured
        ? "Bot token configured"
        : "Set SLACK_BOT_TOKEN on the backend",
    },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold">
          Application integrations
        </h2>
        <p className="mt-1 text-sm text-slate-500">
          Provider credentials stay on the backend. The browser receives
          configuration status only.
        </p>
      </div>

      {loading && (
        <p className="flex items-center gap-2 text-sm text-slate-400">
          <Loader2 className="animate-spin" size={15} />
          Checking integration configuration…
        </p>
      )}

      {error && (
        <p className="flex items-center gap-2 text-sm text-red-300">
          <AlertCircle size={15} />
          {error}
        </p>
      )}

      <div className="grid gap-4 sm:grid-cols-2">
        {cards.map(
          ({ name, description, icon: Icon, configured, detail }) => (
            <div
              key={name}
              className="rounded-xl border border-[#292d3b] bg-[#10131b] p-5"
            >
              <div className="flex items-start justify-between">
                <div className="grid h-11 w-11 place-items-center rounded-xl bg-violet-500/10 text-violet-400">
                  <Icon size={21} />
                </div>

                <span
                  className={`rounded-full px-2.5 py-1 text-[10px] ${
                    configured
                      ? "bg-emerald-500/10 text-emerald-400"
                      : "bg-amber-500/10 text-amber-300"
                  }`}
                >
                  {configured ? "Configured" : "Not configured"}
                </span>
              </div>

              <h3 className="mt-5 text-sm font-semibold">
                {name}
              </h3>

              <p className="mt-2 min-h-10 text-xs leading-5 text-slate-500">
                {description}
              </p>

              <div className="mt-4 flex items-center gap-2 border-t border-[#252936] pt-4 text-xs text-slate-500">
                {configured ? (
                  <CheckCircle2
                    size={14}
                    className="text-emerald-400"
                  />
                ) : (
                  <Lock size={13} />
                )}
                {detail}
              </div>
            </div>
          )
        )}
      </div>
    </div>
  );
}
