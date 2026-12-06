
import { Bell, Search, LogOut } from "lucide-react";

export default function Header({ title, subtitle, onLogout }) {
  return (
    <header className="topbar">
      <div>
        <h1>{title}</h1>
        <p>{subtitle}</p>
      </div>

      <div className="topbar-actions">
        <div className="environment">
          <span className="status-dot" />
          DEMO ENVIRONMENT
        </div>

        <button className="icon-button" aria-label="Search">
          <Search size={18} />
        </button>

        <button className="icon-button" aria-label="Notifications">
          <Bell size={18} />
        </button>
        <button className="icon-button" aria-label="Sign out" title="Sign out" onClick={onLogout}>
          <LogOut size={18} />
        </button>
      </div>
    </header>
  );
}
