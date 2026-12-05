
import { CreditCard, FileSpreadsheet, MessageSquare, GitBranch, Lock, ArrowUpRight } from "lucide-react";

const integrations = [
  { name: "Payment Operations", description: "Analyze synthetic payment transactions.", icon: CreditCard, status: "Available", category: "DEMO TOOL" },
  { name: "Report Generation", description: "Generate structured business reports.", icon: FileSpreadsheet, status: "Available", category: "DEMO TOOL" },
  { name: "Slack", description: "Send workflow notifications.", icon: MessageSquare, status: "Planned", category: "FUTURE INTEGRATION" },
  { name: "GitHub", description: "Manage development workflows.", icon: GitBranch, status: "Planned", category: "FUTURE INTEGRATION" },
];

export default function Integrations() {
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold">Application integrations</h2>
        <p className="mt-1 text-sm text-slate-500">
          Explore the tools and application capabilities available to WebIntentOS.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        {integrations.map(({ name, description, icon: Icon, status, category }) => (
          <div key={name} className="rounded-xl border border-[#292d3b] bg-[#10131b] p-5">
            <div className="flex items-start justify-between">
              <div className="grid h-11 w-11 place-items-center rounded-xl bg-violet-500/10 text-violet-400">
                <Icon size={21}/>
              </div>
              {status === "Available" ?
                <span className="rounded-full bg-emerald-500/10 px-2.5 py-1 text-[10px] text-emerald-400">Available</span> :
                <span className="rounded-full bg-slate-500/10 px-2.5 py-1 text-[10px] text-slate-400">Planned</span>
              }
            </div>

            <p className="mt-5 text-[10px] font-medium tracking-widest text-slate-500">{category}</p>
            <h3 className="mt-2 text-sm font-semibold">{name}</h3>
            <p className="mt-2 min-h-10 text-xs leading-5 text-slate-500">{description}</p>

            <div className="mt-4 flex items-center gap-2 border-t border-[#252936] pt-4 text-xs text-slate-500">
              <Lock size={13}/>
              {status === "Available" ? "Local demonstration capability" : "Not connected"}
              <ArrowUpRight size={13} className="ml-auto"/>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
