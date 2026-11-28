export default function Confetti() {
  return (
    <div className="confetti" aria-hidden="true">
      {[1, 2, 3, 4, 5].map((piece) => (
        <i key={piece} />
      ))}
    </div>
  )
}
