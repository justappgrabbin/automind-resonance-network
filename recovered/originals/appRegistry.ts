import type { AppId, RegistryEntry } from '../types/os';

export const APP_REGISTRY: RegistryEntry[] = [
  { id: 'chat', name: 'Chat', icon: '💬', description: 'Resident conversation and intent console.', type: 'app', runtime: 'panel', mount: 'window', permissions: ['store:read', 'agent:message'], source: 'core', enabled: true, dock: true, order: 10 },
  { id: 'ingest', name: 'Ingest', icon: '📥', description: 'File ingestion and substrate intake.', type: 'app', runtime: 'panel', mount: 'window', permissions: ['filesystem:read', 'rag:write'], source: 'core', enabled: true, dock: true, order: 20 },
  { id: 'builder', name: 'Builder', icon: '🔧', description: 'Generate and repair runtime capsules.', type: 'app', runtime: 'panel', mount: 'window', permissions: ['store:write', 'substrate:mutate'], source: 'core', enabled: true, dock: true, order: 30, dynamic: true },
  { id: 'browser', name: 'Browser', icon: '🌐', description: 'BrowserKernel runtime membrane.', type: 'browser', runtime: 'browser-kernel', mount: 'window', permissions: ['network:read', 'browser:tabs'], source: 'browser-kernel', enabled: true, dock: true, order: 40, dynamic: true },
  { id: 'appcenter', name: 'App Center', icon: '🏪', description: 'Installed app and capsule control room.', type: 'app', runtime: 'panel', mount: 'window', permissions: ['registry:read', 'registry:write'], source: 'appcenter-port', enabled: true, dock: true, order: 50, dynamic: true },
  { id: 'appstore', name: 'App Store', icon: '🛒', description: 'Discover and install capsule apps.', type: 'app', runtime: 'panel', mount: 'window', permissions: ['registry:read', 'store:write'], source: 'appcenter-port', enabled: true, dock: false, order: 60, dynamic: true },
  { id: 'rag', name: 'Dual Server', icon: '🛰️', description: 'Render/RAG dual-server bridge.', type: 'bridge', runtime: 'render-bridge', mount: 'window', permissions: ['network:read', 'network:write', 'rag:read'], source: 'dualserver-rag', enabled: true, dock: true, order: 70, dynamic: true },
  { id: 'terminal', name: 'Terminal', icon: '⌨️', description: 'Command surface and diagnostics.', type: 'tool', runtime: 'panel', mount: 'window', permissions: ['terminal:write', 'store:read'], source: 'core', enabled: true, dock: false, order: 80 },
  { id: 'chart', name: 'Chart', icon: '✨', description: 'Signal and resonance chart surface.', type: 'app', runtime: 'panel', mount: 'window', permissions: ['store:read'], source: 'core', enabled: true, dock: true, order: 90 },
  { id: 'mesh', name: 'Mesh', icon: '🔗', description: 'Federation and substrate mesh state.', type: 'panel', runtime: 'panel', mount: 'window', permissions: ['mesh:read'], source: 'core', enabled: true, dock: false, order: 100 },
  { id: 'settings', name: 'Settings', icon: '⚙️', description: 'OS settings and device preferences.', type: 'panel', runtime: 'panel', mount: 'window', permissions: ['settings:write'], source: 'core', enabled: true, dock: false, order: 110 },
  { id: 'mir', name: 'MIR', icon: '🔮', description: 'Mirror/insight runtime surface.', type: 'agent', runtime: 'panel', mount: 'window', permissions: ['agent:observe'], source: 'core', enabled: true, dock: false, order: 120 },
  { id: 'library', name: 'Library', icon: '📚', description: 'Knowledge and saved substrate library.', type: 'app', runtime: 'panel', mount: 'window', permissions: ['filesystem:read', 'rag:read'], source: 'core', enabled: true, dock: false, order: 130 },
  { id: 'game', name: 'Game', icon: '🎮', description: 'Game/runtime demo capsule.', type: 'app', runtime: 'capsule', mount: 'window', permissions: ['store:read'], source: 'core', enabled: true, dock: false, order: 140 },
  { id: 'fairy', name: 'Fairy', icon: '🧚', description: 'Creative companion runtime capsule.', type: 'agent', runtime: 'capsule', mount: 'window', permissions: ['agent:message'], source: 'core', enabled: true, dock: false, order: 150, dynamic: true },
];

export const PANEL_REGISTRY = APP_REGISTRY.filter((entry) => entry.runtime === 'panel');
export const CAPSULE_REGISTRY = APP_REGISTRY.filter((entry) => entry.runtime === 'capsule' || entry.runtime === 'browser-kernel' || entry.runtime === 'render-bridge');
export const DOCK_REGISTRY = APP_REGISTRY.filter((entry) => entry.dock && entry.enabled).sort((a, b) => a.order - b.order);

export function getRegistryEntry(id: string): RegistryEntry | undefined {
  return APP_REGISTRY.find((entry) => entry.id === id);
}

export function isCoreAppId(id: string): id is AppId {
  return APP_REGISTRY.some((entry) => entry.id === id);
}
