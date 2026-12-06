
import { Bell, Search, LogOut } from "lucide-react";

export default function Header({ title, subtitle, onLogout }) {
  return (
    <header className="relative flex items-center justify-between gap-6 border-b border-[#e8e9e6] bg-[#fafbf9] px-8 py-5">
      <div className="min-w-0">
        <h1 className="text-[23px] font-semibold tracking-[-0.8px] text-[#202521]">
          {title}
        </h1>
        <p className="mt-1 text-[13px] text-[#858b85]">
          {subtitle}
        </p>
      </div>

      <div className="flex shrink-0 items-center gap-3">
        <div className="mr-2 flex items-center gap-2 border-r border-[#e5e7e3] pr-5">
          <span className="relative flex h-2 w-2">
            <span className="absolute inline-flex h-full w-full rounded-full bg-[#72a987] opacity-30" />
            <span className="relative inline-flex h-2 w-2 rounded-full bg-[#57956e]" />
          </span>
          <span className="text-[10px] font-semibold tracking-[1.2px] text-[#777f77]">
            DEMO ENVIRONMENT
          </span>
        </div>

        <button
          className="flex h-10 w-10 items-center justify-center rounded-lg border border-[#e8eae6] bg-white text-[#737b73] transition-colors duration-200 hover:border-[#cbd5cc] hover:bg-[#f0f4ef] hover:text-[#263d2d] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#57956e]"
          aria-label="Search"
        >
          <Search size={17} strokeWidth={1.8} />
        </button>

        <button
          className="relative flex h-10 w-10 items-center justify-center rounded-lg border border-[#e8eae6] bg-white text-[#737b73] transition-colors duration-200 hover:border-[#cbd5cc] hover:bg-[#f0f4ef] hover:text-[#263d2d] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#57956e]"
          aria-label="Notifications"
        >
          <Bell size={17} strokeWidth={1.8} />
        </button>

        <div className="mx-1 h-7 w-px bg-[#e8eae6]" />

        <button
          className="flex h-10 items-center gap-2 rounded-lg border border-[#eadfda] bg-[#fffaf8] px-3 text-[#a16a59] transition-colors duration-200 hover:border-[#d9b9ad] hover:bg-[#f9eeea] hover:text-[#884b3b] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#a16a59]"
          aria-label="Sign out"
          title="Sign out"
          onClick={onLogout}
        >
          <LogOut size={16} strokeWidth={1.8} />
          <span className="text-[12px] font-medium">Sign out</span>
        </button>
      </div>
    </header>
  );
}
