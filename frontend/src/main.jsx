import React from 'react'
import { createRoot } from 'react-dom/client'
// Fonts are bundled so the app looks the same with the internet off.
import '@fontsource/roboto/400.css'
import '@fontsource/roboto/500.css'
import '@fontsource/roboto/700.css'
import '@fontsource/yantramanav/500.css'
import '@fontsource/yantramanav/700.css'
import Root from './Root.jsx'
import './styles.css'

createRoot(document.getElementById('root')).render(<Root />)
