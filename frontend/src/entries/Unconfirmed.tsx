// Says on every other screen that a save or removal was not confirmed, so that
// leaving its screen cannot make it look done.

export type Note = { href: string; text: string }

export default function Unconfirmed({ notes }: { notes: Note[] }) {
  if (notes.length === 0) return null
  return (
    // Stays at the top of the screen, however far down the page has been scrolled.
    <div role="alert" className="sticky top-0 z-10 mb-2 bg-(--rc-surface)">
      {notes.map((note) => (
        <a
          key={note.href}
          href={note.href}
          className="block min-h-11 py-2 text-(--rc-danger) underline"
        >
          <span aria-hidden="true">⚠ </span>
          {note.text} Review
        </a>
      ))}
    </div>
  )
}
