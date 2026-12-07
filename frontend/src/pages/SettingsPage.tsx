import React, { useEffect, useState } from "react";
import { Download, Save, Settings, Shield, Trash2 } from "lucide-react";
import { ConfirmModal } from "../components/ConfirmModal";
import { useTelemetry } from "../contexts/SystemTelemetryContext";
import { api } from "../services/api";

export const SettingsPage: React.FC = () => {
  const { notify } = useTelemetry();
  const [intervalSec, setIntervalSec] = useState(1.0);
  const [retentionDays, setRetentionDays] = useState(30);
  const [exclusions, setExclusions] = useState("");
  const [notificationsEnabled, setNotificationsEnabled] = useState(true);
  const [privacy, setPrivacy] = useState<any>(null);
  const [confirmPurge, setConfirmPurge] = useState(false);

  useEffect(() => {
    api
      .getSettings()
      .then((res) => {
        const s = res.settings;
        setIntervalSec(s.telemetry_interval_seconds);
        setRetentionDays(s.data_retention_days);
        setExclusions((s.scan_exclusions || []).join(", "));
        setNotificationsEnabled(s.notifications_enabled);
        setPrivacy(res.privacy_disclosure);
      })
      .catch(() => {});
  }, []);

  const handleSave = async () => {
    try {
      await api.updateSettings({
        telemetry_interval_seconds: intervalSec,
        data_retention_days: retentionDays,
        scan_exclusions: exclusions.split(",").map((s) => s.trim()).filter(Boolean),
        notifications_enabled: notificationsEnabled,
      });
      notify("success", "Settings Saved", "Runtime telemetry preferences updated.");
    } catch (e: any) {
      notify("error", "Save Failed", e.message);
    }
  };

  const handlePurge = async () => {
    setConfirmPurge(false);
    try {
      await api.purgeHistoryData();
      notify("warning", "History Purged", "Cleared diagnostic, scan, and optimization records.");
    } catch (e: any) {
      notify("error", "Purge Failed", e.message);
    }
  };

  return (
    <div className="space-y-6">
      <div className="glass-card rounded-2xl p-6 flex items-center justify-between">
        <div>
          <div className="flex items-center gap-2 text-cyan-300 text-xs font-mono uppercase tracking-wider">
            <Settings className="w-4 h-4" /> System Settings & Privacy Transparency
          </div>
          <h1 className="text-2xl font-bold text-white mt-1">Configuration, Retention & Data Controls</h1>
        </div>
        <button
          onClick={handleSave}
          className="px-4 py-2.5 rounded-xl bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold flex items-center gap-1.5"
        >
          <Save className="w-4 h-4" /> Save Settings
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="glass-card rounded-2xl p-5 space-y-4 text-xs">
          <h2 className="text-sm font-semibold text-white">Collection & Retention Controls</h2>
          <div>
            <label className="block text-slate-400 mb-1">Telemetry Polling Interval (seconds)</label>
            <input
              type="number"
              step={0.5}
              min={0.5}
              max={10}
              value={intervalSec}
              onChange={(e) => setIntervalSec(parseFloat(e.target.value))}
              className="w-full bg-slate-900 border border-slate-700 rounded-xl px-3 py-2 font-mono text-white"
            />
          </div>
          <div>
            <label className="block text-slate-400 mb-1">Historical Data Retention (days)</label>
            <input
              type="number"
              min={1}
              max={365}
              value={retentionDays}
              onChange={(e) => setRetentionDays(parseInt(e.target.value, 10))}
              className="w-full bg-slate-900 border border-slate-700 rounded-xl px-3 py-2 font-mono text-white"
            />
          </div>
          <div>
            <label className="block text-slate-400 mb-1">Scan Exclusions (comma-separated)</label>
            <input
              value={exclusions}
              onChange={(e) => setExclusions(e.target.value)}
              className="w-full bg-slate-900 border border-slate-700 rounded-xl px-3 py-2 font-mono text-white"
            />
          </div>
          <label className="flex items-center gap-2 text-slate-300 cursor-pointer">
            <input
              type="checkbox"
              checked={notificationsEnabled}
              onChange={(e) => setNotificationsEnabled(e.target.checked)}
              className="accent-cyan-500"
            />
            Enable real-time anomaly toast alerts
          </label>
        </div>

        <div className="glass-card rounded-2xl p-5 space-y-4 text-xs">
          <h2 className="text-sm font-semibold text-white flex items-center gap-2">
            <Shield className="w-4 h-4 text-emerald-400" /> Privacy & Local-Only Guarantee
          </h2>
          {privacy && (
            <div className="space-y-2.5 text-slate-300">
              <div className="p-3 rounded-xl bg-slate-900/75 border border-slate-800">
                <strong className="text-cyan-300">Collected:</strong> {privacy.collected}
              </div>
              <div className="p-3 rounded-xl bg-slate-900/75 border border-slate-800">
                <strong className="text-emerald-300">Never Collected:</strong> {privacy.never_collected}
              </div>
              <div className="p-3 rounded-xl bg-slate-900/75 border border-slate-800">
                <strong className="text-violet-300">Storage:</strong> {privacy.storage}
              </div>
            </div>
          )}

          <div className="flex flex-wrap gap-2 pt-2">
            <a
              href="/api/reports/full_export?format=json"
              className="px-3.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 font-semibold flex items-center gap-1.5"
            >
              <Download className="w-3.5 h-3.5" /> Export Data (JSON)
            </a>
            <button
              onClick={() => setConfirmPurge(true)}
              className="px-3.5 py-2 rounded-xl bg-red-600/80 hover:bg-red-500 text-white font-semibold flex items-center gap-1.5"
            >
              <Trash2 className="w-3.5 h-3.5" /> Delete Historical Data
            </button>
          </div>
        </div>
      </div>

      <ConfirmModal
        open={confirmPurge}
        danger
        title="Delete All Stored Diagnostic & Scan History"
        description="Permanently clears historical diagnostic sessions, thermal forecasts, scan findings, and optimization logs from SQLite."
        confirmLabel="Delete All History"
        onConfirm={handlePurge}
        onCancel={() => setConfirmPurge(false)}
      />
    </div>
  );
};
