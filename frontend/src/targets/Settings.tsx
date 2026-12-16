import { IconText } from '../icons'
import { useState } from 'react'
import { getTargets } from '../api'
import { Switch, Tabs, type Options } from '../effects/choices'
import { setAnimations, useAnimationsSetting } from '../effects/loader'
import ExportSection from '../export/ExportSection'
import { openGuide } from '../guide/open'
import { LoadError, Loading, PageTitle } from '../ui'
import { useLoad } from '../useLoad'
import TargetsForm from './TargetsForm'

const TABS: Options = [
  ['targets', 'Targets'],
  ['data', 'My data'],
  ['app', 'App'],
]

export default function Settings() {
  const { state, reload } = useLoad(getTargets)
  const [tab, setTab] = useState(0)
  // Panels are hidden, not removed, so that switching tabs keeps what was typed.
  const panel = (index: number) => ({
    role: 'tabpanel',
    'aria-label': TABS[index][1],
    hidden: tab !== index,
  })

  return (
    <>
      <PageTitle icon="settings">Settings</PageTitle>
      <Tabs
        label="Settings sections"
        options={TABS}
        selected={tab}
        onChange={setTab}
      />

      <div {...panel(0)}>
        <h2 className="mt-4 text-xl">
          <IconText icon="target">Daily targets</IconText>
        </h2>
        {/* "Who it is not for" in docs/TARGETS.md, shown beside the form. */}
        <aside className="card mt-2 bg-(--rc-surface-alt)! text-sm">
          <p>These are starting estimates, not medical advice.</p>
          <p className="mt-2">
            Not for anyone under 19, pregnant or breastfeeding, or with a
            current or past eating disorder. Ask a health professional if you
            have a medical condition or are underweight.
          </p>
        </aside>
        {state.status === 'loading' && <Loading />}
        {state.status === 'error' && <LoadError onRetry={reload} />}
        {state.status === 'ready' && (
          <TargetsForm initial={state.data.target} />
        )}
      </div>

      {/* Available even if the targets cannot be loaded. */}
      <div {...panel(1)}>
        <ExportSection />
      </div>

      <div {...panel(2)}>
        <AppSettings />
      </div>
    </>
  )
}

function AppSettings() {
  const animations = useAnimationsSetting()
  return (
    <>
      <button type="button" className="button mt-4 w-full" onClick={openGuide}>
        Show the tutorial
      </button>
      <section aria-labelledby="animations" className="mt-4">
        <h2 id="animations" className="text-xl">
          <IconText icon="sparkles">Animations</IconText>
        </h2>
        <Switch
          label="Anime animations"
          checked={animations}
          onChange={setAnimations}
        />
        <p className="text-sm text-(--rc-text-muted)">
          Kept on this device. Off uses plain controls. Your phone&rsquo;s
          reduced-motion setting also turns the effects off.
        </p>
        <p className="text-sm">
          Controls by{' '}
          <a href="/sakuga/LICENSE.txt" className="underline">
            Sakuga VFX (MIT licence)
          </a>
          .
        </p>
      </section>

      <section aria-labelledby="install" className="mt-6 space-y-2">
        <h2 id="install" className="text-xl">
          <IconText icon="phone">Install the app</IconText>
        </h2>
        <p>
          <strong>iPhone:</strong> in Safari, press Share, then Add to Home
          Screen.
        </p>
        <p>
          <strong>Android:</strong> open the browser menu, then press Install
          app.
        </p>
        <p className="text-sm text-(--rc-text-muted)">
          Installing needs the app to be served over HTTPS, which is not set up
          yet.
        </p>
      </section>
    </>
  )
}
