
import { useEffect, useState } from "react";
import {
  CreditCard,
  MessageSquare,
  Lock,
  CheckCircle2,
  AlertCircle,
  Loader2,
  Plug,
  ShieldCheck,
  Server,
  ArrowUpRight,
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
      category: "PAYMENTS",
      accent: "bg-[#edf3f7] text-[#527b96]",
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
      category: "COMMUNICATION",
      accent: "bg-[#f2eef6] text-[#806a99]",
    },
  ];

  const configuredCount = cards.filter(card => card.configured).length;

  return (
    <div className="mx-auto w-full max-w-[1200px] space-y-8 pb-10">
      {/* Heading */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <div className="mb-3 flex items-center gap-2 text-[10px] font-semibold uppercase tracking-[1.7px] text-[#78917d]">
            <Plug size={13} />
            Connections
          </div>

          <h2 className="text-[27px] font-semibold tracking-[-1px] text-[#263329]">
            Application integrations
          </h2>

          <p className="mt-2 max-w-[570px] text-[13px] leading-relaxed text-[#858e84]">
            Manage the availability of external services connected to your execution environment.
          </p>
        </div>

        <div className="flex items-center gap-2 self-start rounded-md border border-[#e1e8e0] bg-[#f4f7f2] px-3 py-2 text-[10px] font-medium text-[#607665]">
          <ShieldCheck size={14} />
          Backend-managed credentials
        </div>
      </div>

      {/* Overview */}
      <section className="grid gap-4 sm:grid-cols-2">
        <div className="flex items-center gap-4 border-y border-[#e5e9e3] py-5">
          <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg bg-[#edf3ed] text-[#638269]">
            <Plug size={20} />
          </div>
          <div>
            <p className="text-[11px] font-medium text-[#8d968b]">
              Available integrations
            </p>
            <p className="mt-1 text-[23px] font-semibold tracking-[-0.7px] text-[#344137]">
              {cards.length}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-4 border-y border-[#e5e9e3] py-5">
          <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg bg-[#edf3ed] text-[#638269]">
            <CheckCircle2 size={20} />
          </div>
          <div>
            <p className="text-[11px] font-medium text-[#8d968b]">
              Configured providers
            </p>
            <p className="mt-1 text-[23px] font-semibold tracking-[-0.7px] text-[#344137]">
              {loading ? "—" : `${configuredCount} / ${cards.length}`}
            </p>
          </div>
        </div>
      </section>

      {/* Loading */}
      {loading && (
        <div className="flex items-center gap-3 rounded-lg border border-[#e2e8e0] bg-white px-4 py-4">
          <Loader2 size={17} className="animate-spin text-[#66856c]" />
          <div>
            <p className="text-[12px] font-semibold text-[#455347]">
              Checking integration configuration
            </p>
            <p className="mt-1 text-[11px] text-[#929a90]">
              Retrieving provider availability from the backend.
            </p>
          </div>
        </div>
      )}

      {/* Error */}
      {error && (
        <div className="flex items-start gap-3 rounded-lg border border-[#efd9d4] bg-[#fff8f6] p-4">
          <AlertCircle size={17} className="mt-0.5 shrink-0 text-[#b45e4d]" />
          <div>
            <p className="text-[12px] font-semibold text-[#984b3d]">
              Integration status unavailable
            </p>
            <p className="mt-1 text-[12px] text-[#a46e63]">{error}</p>
          </div>
        </div>
      )}

      {/* Integration list */}
      <section>
        <div className="mb-5 flex items-end justify-between">
          <div>
            <h3 className="text-[15px] font-semibold text-[#303c32]">
              Connected services
            </h3>
            <p className="mt-1 text-[11px] text-[#929a90]">
              Provider configuration and availability
            </p>
          </div>
          <span className="text-[10px] font-medium text-[#929a90]">
            {cards.length} PROVIDERS
          </span>
        </div>

        <div className="space-y-3">
          {cards.map(
            ({ name, description, icon: Icon, configured, detail, category, accent }) => (
              <div
                key={name}
                className="overflow-hidden rounded-xl border border-[#e2e8e0] bg-white transition-colors hover:border-[#cdd9cc]"
              >
                <div className="flex flex-col gap-5 p-5 sm:flex-row sm:items-start sm:p-6">
                  {/* Provider icon */}
                  <div className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-xl ${accent}`}>
                    <Icon size={23} strokeWidth={1.7} />
                  </div>

                  {/* Provider information */}
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <h4 className="text-[15px] font-semibold text-[#303c32]">
                        {name}
                      </h4>

                      <span className="rounded border border-[#e8ebe5] bg-[#f8faf7] px-2 py-0.5 text-[9px] font-semibold tracking-[1px] text-[#899388]">
                        {category}
                      </span>
                    </div>

                    <p className="mt-2 max-w-[620px] text-[12px] leading-[1.8] text-[#818b80]">
                      {description}
                    </p>

                    {/* Configuration detail */}
                    <div className="mt-4 flex items-start gap-2.5 border-t border-[#edf0eb] pt-4">
                      {configured ? (
                        <CheckCircle2
                          size={15}
                          className="mt-0.5 shrink-0 text-[#64856a]"
                        />
                      ) : (
                        <Lock
                          size={14}
                          className="mt-0.5 shrink-0 text-[#a28a5a]"
                        />
                      )}

                      <div>
                        <p className={`text-[11px] font-semibold ${
                          configured ? "text-[#5c7b61]" : "text-[#8d805f]"
                        }`}>
                          {configured
                            ? "Credentials configured"
                            : "Configuration required"}
                        </p>
                        <p className="mt-1 break-words text-[11px] leading-[1.7] text-[#929a90]">
                          {detail}
                        </p>
                      </div>
                    </div>
                  </div>

                  {/* Status */}
                  <div className="flex shrink-0 items-center sm:justify-end">
                    <span
                      className={`inline-flex items-center gap-1.5 rounded-md border px-3 py-1.5 text-[10px] font-semibold ${
                        configured
                          ? "border-[#dce9dc] bg-[#edf5ed] text-[#527a59]"
                          : "border-[#eee5d2] bg-[#faf5e9] text-[#92783e]"
                      }`}
                    >
                      <span className={`h-1.5 w-1.5 rounded-full ${
                        configured ? "bg-[#6d9973]" : "bg-[#b79b59]"
                      }`} />
                      {configured ? "Configured" : "Not configured"}
                    </span>
                  </div>
                </div>
              </div>
            )
          )}
        </div>
      </section>

      {/* Security information */}
      <section className="flex flex-col gap-4 border-t border-[#e5e9e3] pt-6 sm:flex-row sm:items-start">
        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-[#edf3ed] text-[#66846b]">
          <Server size={19} />
        </div>

        <div>
          <h3 className="text-[13px] font-semibold text-[#3b493d]">
            Credential security
          </h3>
          <p className="mt-1.5 max-w-[680px] text-[11px] leading-[1.9] text-[#899388]">
            Provider credentials remain on the backend. The browser receives
            configuration status only, keeping sensitive integration secrets
            outside the client application.
          </p>
        </div>
      </section>
    </div>
  );
}
