import {Processor} from './registry'
import React from 'react'
import { createRoot } from 'react-dom/client'
import 'maplibre-gl/dist/maplibre-gl.css'
import './style.css'
import { App } from './App'

createRoot(document.getElementById('root')!).render(
  location.hostname==='127.0.0.1'&&location.search==='?processor'
    ? <Processor/> : <React.StrictMode><App /></React.StrictMode>)

if (import.meta.env.PROD && 'serviceWorker' in navigator) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register(new URL('./sw.js', document.baseURI)).catch(console.warn)
  })
}
