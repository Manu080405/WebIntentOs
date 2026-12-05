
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
    <aside className="sidebar">
      <div className="brand">
        <div className="brand-icon"><Workflow size={21} /></div>
        <div>
          <h2>WebIntent<span>OS</span></h2>
          <p>EXECUTION PLATFORM</p>
        </div>
        <ChevronLeft size={17} className="collapse-icon" />
      </div>

      <div className="workspace-label">WORKSPACE</div>

      <nav className="nav-list">
        {navigation.map(({ label, path, icon: Icon }) => (
          <NavLink
            key={path}
            to={path}
            end={path === "/"}
            className={({ isActive }) =>
              `nav-item ${isActive ? "active" : ""}`
            }
          >
            <Icon size={18} />
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="sidebar-bottom">
        <div className="system-status">
          <span className="status-dot" />
          <span>System operational</span>
        </div>
        <div className="profile">
          <div className="avatar">W</div>
          <div>
            <strong>Demo Workspace</strong>
            <p>Local environment</p>
          </div>
        </div>
      </div>
    </aside>
  );
}
