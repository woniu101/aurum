import { invoke, isTauri } from '@tauri-apps/api/core'
import { listen } from '@tauri-apps/api/event'
import { useSyncExternalStore } from 'react'
import { applyMarket } from './data'
import type { AlertRule, HistoryRow } from './data'
import { WebRuntime } from './platform/web'

export interface Quote { bankId: string; buy: number; sell: number; previous: number; sellPrevious: number; timestamp: number; receivedAt: number }
export interface AlertEvent { id?: string; time: number; sourceTime?: number; ruleId: string; bankId?: string; side?: string; price?: number; target?: number; message: string; read?: boolean; delivery?: string }
export interface MarketSnapshot {
  quotes: Record<string, Quote>; trends: Record<string, { time: string; price: number }[]>;
  bars: Record<string, HistoryRow[]>; errors: Record<string, string>; rules: AlertRule[];
  settings: Record<string, unknown>; events: AlertEvent[]; updatedAt: number
}
export const desktop = isTauri()
let state: MarketSnapshot = { quotes: {}, trends: {}, bars: {}, errors: {}, rules: [], settings: {}, events: [], updatedAt: 0 }
const subscribers = new Set<() => void>()
export function mergeMarket(current: MarketSnapshot, patch: Partial<MarketSnapshot>): MarketSnapshot { return { ...current, ...patch } }
function update(patch: Partial<MarketSnapshot>) { state = mergeMarket(state, patch); applyMarket(state); subscribers.forEach(fn => fn()) }
const browser = new WebRuntime(() => state, update)
export function useMarket() { return useSyncExternalStore(fn => { subscribers.add(fn); return () => subscribers.delete(fn) }, () => state) }
export async function initialize() {
  if (!desktop) { await browser.start(); return }
  const pending: Partial<MarketSnapshot>[] = []
  let ready = false
  await listen<Partial<MarketSnapshot>>('market', event => ready ? update(event.payload) : pending.push(event.payload))
  await listen<{ page: string; panel?: string }>('navigate', event => window.dispatchEvent(new CustomEvent('aurum-navigate', { detail: event.payload })))
  await listen<string>('notification-test', event => window.dispatchEvent(new CustomEvent('aurum-error', { detail: event.payload })))
  update(await invoke<MarketSnapshot>('snapshot'))
  ready = true
  pending.forEach(update)
}
export function usePreference<T>(key: string, initial: T): [T, (value: T | ((prev: T) => T)) => void] {
  const current = useMarket()
  const value = (key === 'alerts' ? current.rules : current.settings[key] ?? initial) as T
  const set = (next: T | ((prev: T) => T)) => {
    const previous = (key === 'alerts' ? state.rules : state.settings[key] ?? initial) as T
    const computed = typeof next === 'function' ? (next as (prev: T) => T)(previous) : next
    if (!desktop) { void browser.set(key, computed).catch(error => window.dispatchEvent(new CustomEvent('aurum-error', { detail: String(error) }))); return }
    // Commit only after the SQLite write succeeds. Rust emits the authoritative snapshot.
    void invoke(key === 'alerts' ? 'set_rules' : 'set_setting', key === 'alerts' ? { rules: computed } : { key, value: computed })
      .catch(error => window.dispatchEvent(new CustomEvent('aurum-error', { detail: String(error) })))
  }
  return [value, set]
}
export async function refreshQuotes() { if (desktop) await invoke('refresh'); else await browser.refresh() }
export async function acknowledgeAlert(id?: string) { if (desktop) await invoke('acknowledge_alert', { id: id ?? null }); else await browser.acknowledge(id) }
export async function testNotification(sound: boolean) {
  try { if (desktop) await invoke('test_notification', { sound }); else await browser.test(sound) }
  catch (error) { window.dispatchEvent(new CustomEvent('aurum-error', { detail: String(error) })) }
}
export async function showMain(page = 'overview', panel?: 'floating' | 'taskbar') { if (desktop) await invoke('show_main', { page, panel }) }
export async function taskbarStatus(): Promise<{ embedded: boolean; message: string }> {
  return desktop ? invoke('taskbar_status') : { embedded: false, message: '请在桌面程序内开启任务栏显示' }
}
