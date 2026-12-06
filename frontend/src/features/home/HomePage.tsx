import { Link } from 'react-router-dom'

export function HomePage() {
  return <main className="container home-page">
    <header className="home-intro">
      <div className="home-brand">
        <div className="glass-card home-brand-mark">
          <img src="/favicon.svg" alt="" width="56" height="56" />
        </div>
        <h1>FC</h1>
      </div>
      <p className="home-description">Проходите уроки и проверяйте решения прямо в браузере. Если хотите поделиться знаниями, соберите свой курс из уроков и задач.</p>
    </header>

    <div className="home-details-grid">
      <section className="glass-card home-detail" aria-labelledby="home-learn-title">
        <h2 id="home-learn-title">Учиться на практике</h2>
        <p>Уроки открываются по порядку, прогресс виден в профиле. Решения задач по Python проверяются автоматически по тестам.</p>
        <div className="home-detail-actions">
          <Link className="glass-button" to="/courses">Смотреть курсы</Link>
        </div>
      </section>
      <section className="glass-card home-detail" aria-labelledby="home-create-title">
        <h2 id="home-create-title">Создавать свои курсы</h2>
        <p>Добавляйте уроки и задания. Для задач можно задать стартовый код и тесты.</p>
        <div className="home-detail-actions">
          <Link className="glass-button" to="/courses/new">Создать курс</Link>
        </div>
      </section>
    </div>
  </main>
}
