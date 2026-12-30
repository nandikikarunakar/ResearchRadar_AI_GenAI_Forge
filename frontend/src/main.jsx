import React from 'react'
import { createRoot } from 'react-dom/client'
import '@fontsource-variable/inter/index.css'
import '@fontsource-variable/source-serif-4/index.css'
import '@fontsource-variable/source-serif-4/wght-italic.css'
import './style.css'
import App from './App'

class Boundary extends React.Component {
  state = { failed: false }
  static getDerivedStateFromError() {
    return { failed: true }
  }
  render() {
    if (this.state.failed)
      return (
        <section role="alert" className="notice">
          <h2>ResearchRadar could not display this view.</h2>
          <button
            className="secondary"
            onClick={() => {
              history.replaceState(null, '', location.pathname)
              location.reload()
            }}
          >
            Return to discovery
          </button>
          <button className="primary" onClick={() => location.reload()}>
            Reload page
          </button>
        </section>
      )
    return this.props.children
  }
}
createRoot(document.getElementById('root')).render(
  <Boundary>
    <App />
  </Boundary>,
)
