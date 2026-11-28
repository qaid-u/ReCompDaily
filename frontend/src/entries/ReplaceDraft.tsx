// Repeating a meal must not silently drop a new meal already being typed.
import { IconText } from '../icons'
import { useEffect, useRef } from 'react'
import Button from '../effects/Button'

export default function ReplaceDraft({
  at,
  onReplace,
  onKeep,
}: {
  at: string
  onReplace: () => void
  onKeep: () => void
}) {
  const question = useRef<HTMLDivElement>(null)
  useEffect(() => question.current?.focus(), [at])
  return (
    <div
      ref={question}
      role="group"
      aria-labelledby="replace-draft"
      tabIndex={-1}
      className="card my-3 space-y-2"
    >
      <p id="replace-draft" className="font-extrabold">
        Replace the new meal you started with a copy of the {at} meal?
      </p>
      <Button onClick={onReplace}>
        <IconText icon="repeat">Replace it</IconText>
      </Button>
      <Button onClick={onKeep}>
        <IconText icon="close">Keep what I typed</IconText>
      </Button>
    </div>
  )
}
