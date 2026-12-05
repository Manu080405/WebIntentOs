
import { BrowserRouter, Routes, Route, useLocation } from "react-router-dom";
import Sidebar from "./components/Sidebar";
import Header from "./components/Header";

import Overview from "./pages/Overview";
import Workspace from "./pages/Workspace";
import Executions from "./pages/Executions";
import Audit from "./pages/Audit";
import Integrations from "./pages/Integrations";

import "./App.css";

const pageInfo = {
  "/": ["Overview", "Monitor your intelligent operations."],
  "/workspace": ["Intent Workspace", "Turn objectives into executable workflows."],
  "/executions": ["Executions", "Monitor workflow execution and results."],
  "/audit": ["Audit History", "Track and inspect system activities."],
  "/integrations": ["Integrations", "Manage connected application capabilities."],
};

function AppLayout() {
  const location = useLocation();
  const [title, subtitle] = pageInfo[location.pathname] || pageInfo["/"];

  return (
    <div className="app-layout">
      <Sidebar />

      <main className="main-area">
        <Header title={title} subtitle={subtitle} />

        <div className="page-content">
          <Routes>
            <Route path="/" element={<Overview />} />
            <Route path="/workspace" element={<Workspace />} />
            <Route path="/executions" element={<Executions />} />
            <Route path="/audit" element={<Audit />} />
            <Route path="/integrations" element={<Integrations />} />
          </Routes>
        </div>
      </main>
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AppLayout />
    </BrowserRouter>
  );
}
