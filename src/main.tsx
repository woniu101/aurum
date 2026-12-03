import React from 'react'
import ReactDOM from 'react-dom/client'
const App = React.lazy(() => import('./App'))
const NativeMenu = React.lazy(() => import('./components/NativeMenu'))
const DesktopNotice = React.lazy(() => import('./components/DesktopNotice'))
import './styles.css'
import './floating.css'
import './desktop-v04.css'
import './desktop-v05.css'
import './desktop-v1.css'
import './mobile.css'
import './updates.css'
import './desktop-notices.css'
import { initialize, desktop } from './market'

document.documentElement.dataset.platform = desktop ? 'desktop' : 'web'
if (!desktop) history.scrollRestoration = 'manual'
if (new URLSearchParams(location.search).get('window') === 'floating') document.documentElement.classList.add('native-floating')
const menuWindow = new URLSearchParams(location.search).get('window') === 'menu'
if (menuWindow) document.documentElement.classList.add('native-menu')
const noticeWindow = desktop && new URLSearchParams(location.search).get('window') === 'notification'
if (noticeWindow) document.documentElement.classList.add('native-notification')
if (!menuWindow && !noticeWindow) initialize().catch(error => window.dispatchEvent(new CustomEvent('aurum-error', { detail: String(error) })))

ReactDOM.createRoot(document.getElementById('root')!).render(<React.StrictMode><React.Suspense fallback={<div className="app-loading">正在载入 Aurum…</div>}>{noticeWindow ? <DesktopNotice /> : menuWindow ? <NativeMenu /> : <App />}</React.Suspense></React.StrictMode>)
