
import { NavLink } from "react-router-dom";
import {
  LayoutDashboard,
  Workflow,
  Activity,
  History,
  Plug,
  Command,
  ChevronLeft,
} from "lucide-react";

const navigation = [
  { label: "Overview", path: "/", icon: LayoutDashboard },
  { label: "Intent Workspace", path: "/workspace", icon: Command },
  { label: "Executions", path: "/executions", icon: Activity },
  { label: "Audit History", path: "/audit", icon: History },
  { label: "Integrations", path: "/integrations", icon: Plug },
];

export default function Sidebar() {
  return (
    <aside className="flex h-screen w-[260px] shrink-0 flex-col border-r border-[#e7e9e5] bg-[#f8f9f7] px-5 py-6">
      {/* Brand */}
      <div className="flex items-center gap-3 border-b border-[#e7e9e5] px-1 pb-7">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#253c30] text-white">
          <Workflow size={21} strokeWidth={1.8} />
        </div>

        <div className="min-w-0 flex-1">
          <h2 className="text-[19px] font-semibold tracking-[-0.8px] text-[#202922]">
            WebIntent<span className="font-normal text-[#72917c]">OS</span>
          </h2>
          <p className="mt-0.5 text-[9px] font-semibold tracking-[1.8px] text-[#929990]">
            EXECUTION PLATFORM
          </p>
        </div>

        <ChevronLeft size={17} className="text-[#a3aaa2]" />
      </div>

      {/* Navigation */}
      <div className="mb-3 mt-8 px-2">
        <span className="text-[10px] font-semibold tracking-[1.5px] text-[#9a9f98]">
          WORKSPACE
        </span>
      </div>

      <nav className="flex flex-col gap-1">
        {navigation.map(({ label, path, icon: Icon }) => (
          <NavLink
            key={path}
            to={path}
            end={path === "/"}
            className={({ isActive }) =>
              `group relative flex items-center gap-3 rounded-lg px-3.5 py-3 text-[13px] font-medium transition-all duration-200 ${
                isActive
                  ? "bg-[#e9efe9] text-[#294c36]"
                  : "text-[#737b73] hover:bg-[#eff1ed] hover:text-[#293b2e]"
              }`
            }
          >
            {({ isActive }) => (
              <>
                {isActive && (
                  <span className="absolute bottom-2 left-0 top-2 w-[3px] rounded-r-full bg-[#547c60]" />
                )}
                <Icon
                  size={18}
                  strokeWidth={isActive ? 2.1 : 1.7}
                  className={
                    isActive
                      ? "text-[#456e51]"
                      : "text-[#929990] transition-colors group-hover:text-[#547c60]"
                  }
                />
                <span>{label}</span>
              </>
            )}
          </NavLink>
        ))}
      </nav>

      {/* Bottom section */}
      <div className="mt-auto">
        {/* <div className="mb-5 flex items-center gap-2.5 rounded-lg border border-[#e5e9e3] bg-white px-3.5 py-3">
          <span className="relative flex h-2 w-2">
            <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-[#6da27a] opacity-20" />
            <span className="relative h-2 w-2 rounded-full bg-[#57956e]" />
          </span>
          <span className="text-[11px] font-medium text-[#66766a]">
            System operational
          </span>
          <span className="ml-auto text-[9px] font-semibold tracking-wide text-[#8ba18e]">
            LIVE
          </span>
        </div> */}

        {/* <div className="flex items-center gap-3 border-t border-[#e7e9e5] px-1 pt-5">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-[#e7ebe5] text-[14px] font-semibold text-[#45624b]">
            W
          </div>

          <div className="min-w-0">
            <strong className="block truncate text-[12px] font-semibold text-[#303b32]">
              Demo Workspace
            </strong>
            <p className="mt-0.5 text-[11px] text-[#929990]">
              Local environment
            </p>
          </div>

          <div className="ml-auto h-1.5 w-1.5 rounded-full bg-[#78a583]" />
        </div> */}
      </div>
    </aside>
  );
}
