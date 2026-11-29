# PropWizard - NBA Statistics & Analytics Platform

PropWizard is a comprehensive NBA statistics and analytics platform that provides real-time game data, player statistics, team information, and advanced game insights.

## 🏀 Features

### Games
- **Live Game Tracking**: Real-time scores, play-by-play, and game statistics
- **Game Timeline**: Interactive timeline showing all scoring plays with collapsible quarters
- **Smart Navigation**: Automatic routing to lineups (future games) or live stats (active/finished games)
- **Timezone Support**: Game times displayed in your local timezone

### Players & Teams
- **Player Profiles**: Detailed statistics, career information, and performance metrics
- **Team Pages**: Team rosters, statistics, and game schedules
- **Advanced Filtering**: Search and filter players by various criteria

### Analytics
- **Box Score Analysis**: Comprehensive game statistics for both teams
- **Quarter-by-Quarter Stats**: Detailed breakdown of player performance per quarter
- **Shot Charts**: Visual representation of shot attempts and makes
- **Play-by-Play**: Complete game action timeline with assists, rebounds, and turnovers

## 🛠️ Tech Stack

### Frontend
- **React 18** with TypeScript
- **Vite** - Fast build tool and dev server
- **TailwindCSS** - Utility-first CSS framework
- **Framer Motion** - Animation library
- **React Router** - Client-side routing
- **date-fns** - Date manipulation

### Backend
- **FastAPI** (Python) - Modern, fast web framework
- **SQLAlchemy** - SQL toolkit and ORM
- **PostgreSQL** - Database
- **nba_api** - Official NBA statistics API wrapper
- **BeautifulSoup4** - Web scraping for lineups

## 📦 Installation

### Prerequisites
- Node.js 18+ and npm
- Python 3.9+
- PostgreSQL 13+

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

The frontend will be available at `http://localhost:5173`

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies (requirements-dev.txt inclui pytest)
pip install -r requirements-dev.txt
playwright install chromium   # usado pelo scraper de props

# Set up environment variables
cp ../.env.example ../.env
# Edit .env: DATABASE_URL e JWT_SECRET são obrigatórios

# Criar / atualizar o esquema da base de dados (Alembic)
python db_migrate.py

# Populate teams and players (optional)
python -m scripts.player_info_data

# Run the server
uvicorn main:app --reload --port 8082
```

The backend API will be available at `http://localhost:8082`

### Worker (tarefas agendadas)

As tarefas periódicas correm num processo separado, **não** dentro da API:

```bash
cd backend
python worker.py
```

| Tarefa | Intervalo | O que faz |
|---|---|---|
| `refresh_live` | 10 s | placar ao vivo + boxscore/play-by-play dos jogos a decorrer → Redis |
| `grade_bets` | 5 min | avalia apostas pendentes |
| `refresh_gamelogs` | 1 h | gamelogs das equipas que jogaram |
| `update_scores` | 1 h | resultados em falta |
| `update_schedule` | 6 h | calendário (ontem + 7 dias) |
| `refresh_props` | 30 min | scraping das props |

- No Docker é o serviço `worker` do `docker-compose.yml`.
- A API lê os dados ao vivo do Redis (`clients/nba_live.py`): só um pedido de cada vez vai à
  NBA por chave, e se a NBA falhar é devolvida a última cópia boa.
- Cada tarefa tem um lock no Redis, por isso é seguro correr a API com vários workers
  (`uvicorn --workers N`) e nunca há duas avaliações de apostas ao mesmo tempo.
- Estado: `GET /admin/jobs` (header `X-Admin-Key`). Correr uma tarefa já:
  `POST /admin/jobs/{id}/run`.

### Base de dados e migrações (Alembic)

O esquema é gerido pelo Alembic (`backend/migrations/`). Depois de alterar o `models.py`:

```bash
cd backend
alembic revision --autogenerate -m "descrição da alteração"   # gera a migração
# rever o ficheiro gerado em migrations/versions/
python db_migrate.py                                           # aplica
```

O `db_migrate.py` corre automaticamente no arranque do container do backend. Bases de dados
antigas (sem Alembic) são detetadas, completadas e marcadas na migração inicial.

### Testes

```bash
cd backend
pytest                                    # usa SQLite
TEST_DATABASE_URL=postgresql://postgres:postgres@localhost:5433/appdb_test pytest   # Postgres
```

O CI (GitHub Actions) corre os testes contra Postgres e confirma que os models e as migrações
estão sincronizados (`alembic check`).

### Dependências

As versões estão fixas em `requirements.txt`. Para atualizar uma biblioteca, muda a versão,
corre os testes e faz commit. Não usar versões sem `==`.

The backend API will be available at `http://localhost:8082`

## 🗂️ Project Structure

```
PropWizard/
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── games/          # Games page components
│   │   │   ├── game-live/      # Live game components
│   │   │   └── ui/             # Reusable UI components
│   │   ├── pages/              # Page components
│   │   ├── layouts/            # Layout components
│   │   ├── routes/             # Route configuration
│   │   └── hooks/              # Custom React hooks
│   └── package.json
├── backend/
│   ├── main.py                 # FastAPI application entry
│   ├── games.py                # Games endpoints
│   ├── players.py              # Players endpoints
│   ├── teams.py                # Teams endpoints
│   ├── lineups_scraper.py      # Rotowire scraper
│   ├── models.py               # Database models
│   └── requirements.txt
└── README.md
```

## 🔑 Key Components

### Frontend Components

- **GameCard** - Individual game card with teams, scores, and time
- **DateNavigator** - Date selection and navigation
- **GamesGrid** - Responsive grid of game cards
- **GameHeader** - Live game header with scores
- **GameScoringTimeline** - Interactive timeline of scoring plays

### Backend Endpoints

- `GET /games/` - List games by date
- `GET /game/{id}/boxscore` - Get game box score
- `GET /game/{id}/playbyplay` - Get play-by-play data
- `GET /players/` - List all players
- `GET /player/{id}` - Get player details
- `GET /teams/` - List all teams
- `GET /team/{id}` - Get team details

## 🎯 Usage

1. **Browse Games**: Navigate to the Games page to see today's NBA schedule
2. **View Future Games**: Click on upcoming games to see projected lineups from Rotowire
3. **Watch Live Games**: Click on active games to see real-time statistics and play-by-play
4. **Explore Players**: Search and filter players, view detailed statistics
5. **Analyze Teams**: View team rosters and performance metrics

## 🔧 Configuration

### Environment Variables

Create a `.env` file in the backend directory (use `.env.example` as template):

```env
# Database Configuration
DATABASE_URL=postgresql://username:password@localhost:5432/appdb

# API Keys (optional, for future use)
# NBA_API_KEY=your_api_key_here
```

**Important**: Never commit the `.env` file to git. It's already included in `.gitignore`.

## 🚀 Deployment

### Frontend
```bash
cd frontend
npm run build
# Deploy the 'dist' folder to your hosting service
```

### Backend
```bash
cd backend
# Use gunicorn or uvicorn for production
gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker
```

## 📝 API Documentation

Once the backend is running, visit `http://localhost:8082/docs` for interactive API documentation (Swagger UI).

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License.

## 🙏 Acknowledgments

- NBA API for providing comprehensive basketball statistics
- Rotowire for lineup projections
- The React and FastAPI communities

## 📧 Contact

For questions or support, please open an issue on GitHub.

---

**Built with ❤️ for NBA fans and analytics enthusiasts**
