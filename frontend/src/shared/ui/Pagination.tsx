import { Link } from 'react-router-dom'

export function Pagination({ page, pages, label }: { page: number; pages: number; label: string }) {
  if (pages < 1 || page > pages) return null
  return <nav aria-label={label} className="pagination">
    {page > 1 && <Link className="glass-button" to={`?page=${page - 1}`}>← Назад</Link>}
    <span aria-current="page">Страница {page} из {pages}</span>
    {page < pages && <Link className="glass-button" to={`?page=${page + 1}`}>Далее →</Link>}
  </nav>
}
