import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { PresentationModal } from "./components/PresentationModal";
import { ShellLayout } from "./components/ShellLayout";
import { SystemTelemetryProvider } from "./contexts/SystemTelemetryContext";
import { AgentSetupPage } from "./pages/AgentSetupPage";
import { CausalMindPage } from "./pages/CausalMindPage";
import { CommandCenterPage } from "./pages/CommandCenterPage";
import { DiagnosticsPage } from "./pages/DiagnosticsPage";
import { OptimizerPage } from "./pages/OptimizerPage";
import { ProcessesPage } from "./pages/ProcessesPage";
import { ResearchPage } from "./pages/ResearchPage";
import { SecurityPage } from "./pages/SecurityPage";
import { SettingsPage } from "./pages/SettingsPage";
import { SimulationPage } from "./pages/SimulationPage";
import { ThermalPage } from "./pages/ThermalPage";

const queryClient = new QueryClient();

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <SystemTelemetryProvider>
          <ShellLayout>
            <Routes>
              <Route path="/" element={<CommandCenterPage />} />
              <Route path="/diagnostics" element={<DiagnosticsPage />} />
              <Route path="/thermal" element={<ThermalPage />} />
              <Route path="/security" element={<SecurityPage />} />
              <Route path="/processes" element={<ProcessesPage />} />
              <Route path="/optimizer" element={<OptimizerPage />} />
              <Route path="/causalmind" element={<CausalMindPage />} />
              <Route path="/simulation" element={<SimulationPage />} />
              <Route path="/research" element={<ResearchPage />} />
              <Route path="/agent-setup" element={<AgentSetupPage />} />
              <Route path="/settings" element={<SettingsPage />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </ShellLayout>
          <PresentationModal />
        </SystemTelemetryProvider>
      </BrowserRouter>
    </QueryClientProvider>
  );
}

export default App;
