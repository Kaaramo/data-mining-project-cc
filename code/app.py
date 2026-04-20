"""Dashboard Streamlit — TripAdvisor Nationality Scraper."""

import asyncio
import sys
from pathlib import Path

import streamlit as st

# Fix pour asyncio sur Windows
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

st.set_page_config(
    page_title="TripAdvisor Scraper",
    page_icon="🍽️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# CSS custom pour un look premium sombre
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

    .stApp { font-family: 'Inter', sans-serif; }

    /* Accent color */
    .stProgress .st-bo { background-color: #00AF87; }
    div[data-testid="stMetricValue"] { font-size: 2rem; font-weight: 700; }

    /* Cards */
    .stat-card {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        border: 1px solid #2a2a4a;
        border-radius: 16px;
        padding: 1.5rem;
        text-align: center;
    }
    .stat-card h2 { color: #00AF87; font-size: 2.5rem; margin: 0; }
    .stat-card p { color: #8892b0; font-size: 0.9rem; margin: 0.5rem 0 0 0; }

    /* Sidebar */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0a192f 0%, #112240 100%);
    }
    section[data-testid="stSidebar"] .stMarkdown { color: #ccd6f6; }

    /* Headers */
    h1 { color: #ccd6f6 !important; }
    h2, h3 { color: #8892b0 !important; }
</style>
""", unsafe_allow_html=True)

# ============ Sidebar Navigation ============
st.sidebar.markdown("## 🍽️ TripAdvisor Scraper")
st.sidebar.markdown("---")
page = st.sidebar.radio(
    "Navigation",
    ["🏠 Accueil", "🚀 Lancer le Scraping", "📊 Resultats", "🌍 Nationalites", "📥 Exports"],
    label_visibility="collapsed",
)
st.sidebar.markdown("---")
st.sidebar.markdown(
    "<small style='color:#4a5568'>ENSA Tetouan | Web Mining M242<br>Prof. Imad Sassi</small>",
    unsafe_allow_html=True,
)


def run_async(coro):
    """Helper pour executer une coroutine async dans Streamlit."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


# ============ Page: Accueil ============
if page == "🏠 Accueil":
    st.markdown("# 🍽️ TripAdvisor Nationality Scraper")
    st.markdown("### Decouvrez les nationalites des clients qui frequentent les restaurants de 5 grandes villes")
    st.markdown("---")

    cols = st.columns(5)
    cities_info = [
        ("🇫🇷", "Paris", "g187147"),
        ("🇪🇸", "Barcelone", "g187497"),
        ("🇯🇵", "Tokyo", "g298184"),
        ("🇲🇦", "Marrakech", "g293734"),
        ("🇲🇦", "Casablanca", "g293732"),
    ]
    for col, (flag, name, geo) in zip(cols, cities_info):
        with col:
            st.markdown(f"""
            <div class="stat-card">
                <h2>{flag}</h2>
                <p><strong>{name}</strong><br><code>{geo}</code></p>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### Architecture")
    st.code("""
Crawl4AI (Chromium headless + stealth)
    ↓ proxy
ScraperAPI (IP residentielle → bypass DataDome)
    ↓
TripAdvisor (HTML complet)
    ↓ parsing
lxml + xpath (extraction review cards + nationalite inline)
    ↓
pycountry (normalisation ISO)
    ↓
SQLAlchemy → SQLite
    """, language="text")

    # Stats live depuis la BDD
    try:
        from scraper.services.aggregator import get_city_stats
        stats = run_async(get_city_stats())
        if not stats.empty:
            st.markdown("### Donnees collectees")
            st.dataframe(
                stats.style.format({
                    "coverage": "{:.1f}%",
                }),
                use_container_width=True,
                hide_index=True,
            )
    except Exception:
        st.info("Aucune donnee encore collectee. Lancez un scraping pour commencer.")


# ============ Page: Lancer le Scraping ============
elif page == "🚀 Lancer le Scraping":
    st.markdown("# 🚀 Lancer le Scraping")
    st.markdown("---")

    col1, col2 = st.columns(2)
    with col1:
        city = st.selectbox(
            "Ville cible",
            ["paris", "barcelone", "tokyo", "marrakech", "casablanca"],
            format_func=lambda x: {"paris": "🇫🇷 Paris", "barcelone": "🇪🇸 Barcelone",
                                    "tokyo": "🇯🇵 Tokyo", "marrakech": "🇲🇦 Marrakech",
                                    "casablanca": "🇲🇦 Casablanca"}[x],
        )
        limit = st.slider("Nombre de restaurants", min_value=5, max_value=500, value=50, step=5)

    with col2:
        reviews_per_resto = st.slider("Reviews par restaurant", min_value=5, max_value=100, value=15, step=5)
        delay = st.slider("Delai entre pages (s)", min_value=1.0, max_value=10.0, value=3.0, step=0.5)

    est_requests = (limit // 30 + 1) + limit
    est_time_min = est_requests * 30 / 60

    st.markdown(f"""
    **Estimation** : ~{est_requests} requetes ScraperAPI | ~{est_time_min:.0f} min
    """)

    if st.button("🚀 Lancer le Scraping", type="primary", use_container_width=True):
        from scraper.services.scraping_service import run_scraping
        from scraper.utils.logger import configure_logger

        configure_logger(city=city)

        progress_bar = st.progress(0, text="Initialisation...")
        status = st.empty()

        try:
            stats = run_async(run_scraping(
                city_name=city,
                limit=limit,
                reviews_per_resto=reviews_per_resto,
                delay=delay,
            ))

            progress_bar.progress(100, text="Termine !")

            st.success("Scraping termine avec succes !")
            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Restaurants", stats.restaurants)
            col2.metric("Reviews", stats.reviews)
            col3.metric("Users", stats.users)
            pct = (stats.users_identified / stats.users * 100) if stats.users else 0
            col4.metric("Nationalites", f"{stats.users_identified} ({pct:.0f}%)")

            duration_min = int(stats.duration_seconds // 60)
            duration_sec = stats.duration_seconds % 60
            st.info(f"Duree : {duration_min}m {duration_sec:.0f}s")

        except Exception as e:
            progress_bar.progress(0, text="Erreur")
            st.error(f"Erreur : {e}")


# ============ Page: Resultats ============
elif page == "📊 Resultats":
    st.markdown("# 📊 Resultats")
    st.markdown("---")

    try:
        from scraper.services.aggregator import get_city_stats
        stats = run_async(get_city_stats())

        if stats.empty:
            st.info("Aucune donnee. Lancez un scraping d'abord.")
        else:
            # KPI cards
            total_restos = stats["restaurants"].sum()
            total_reviews = stats["reviews"].sum()
            total_users = stats["users"].sum()
            total_identified = stats["identified"].sum()
            pct = (total_identified / total_users * 100) if total_users else 0

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Total Restaurants", f"{total_restos:,}")
            c2.metric("Total Reviews", f"{total_reviews:,}")
            c3.metric("Total Users", f"{total_users:,}")
            c4.metric("Couverture Nationalites", f"{pct:.1f}%")

            st.markdown("### Statistiques par ville")
            st.dataframe(
                stats.style.format({"coverage": "{:.1f}%"}).background_gradient(
                    subset=["coverage"], cmap="Greens"
                ),
                use_container_width=True,
                hide_index=True,
            )

            # Top restaurants d'une ville
            st.markdown("---")
            city_list = stats["city"].tolist()
            selected = st.selectbox("Voir les restaurants de", city_list)

            from sqlalchemy import text as sa_text
            from scraper.db import get_session

            async def get_restos(city_name):
                async with get_session() as s:
                    r = await s.execute(sa_text("""
                        SELECT r.rank, r.name, r.ta_id,
                               COUNT(rv.id) AS reviews,
                               ROUND(AVG(rv.rating), 1) AS avg_rating
                        FROM restaurants r
                        JOIN cities c ON r.city_id = c.id
                        LEFT JOIN reviews rv ON rv.restaurant_id = r.id
                        WHERE c.name = :city
                        GROUP BY r.id
                        ORDER BY r.rank
                    """), {"city": city_name})
                    return r.fetchall()

            import pandas as pd
            rows = run_async(get_restos(selected))
            if rows:
                df = pd.DataFrame(rows, columns=["Rank", "Restaurant", "TA ID", "Reviews", "Avg Rating"])
                st.dataframe(df, use_container_width=True, hide_index=True)

    except Exception as e:
        st.error(f"Erreur : {e}")


# ============ Page: Nationalites ============
elif page == "🌍 Nationalites":
    st.markdown("# 🌍 Classement des Nationalites")
    st.markdown("---")

    try:
        from scraper.services.aggregator import (
            cross_city_matrix,
            get_city_stats,
            rank_nationalities_all_cities,
            rank_nationalities_by_city,
        )
        import plotly.express as px
        import plotly.graph_objects as go

        stats = run_async(get_city_stats())
        if stats.empty:
            st.info("Aucune donnee. Lancez un scraping d'abord.")
        else:
            city_list = stats["city"].tolist()

            # Selector ville ou global
            mode = st.radio("Vue", ["Par ville", "Global (toutes villes)", "Comparatif cross-villes"], horizontal=True)

            if mode == "Par ville":
                selected = st.selectbox("Ville", city_list)
                df = run_async(rank_nationalities_by_city(selected))

                if df.empty:
                    st.warning(f"Pas de nationalites identifiees pour {selected}")
                else:
                    # Top 10 bar chart
                    top10 = df.head(10)
                    fig = px.bar(
                        top10, x="country_iso", y="percentage",
                        color="percentage",
                        color_continuous_scale=["#112240", "#00AF87"],
                        title=f"Top 10 Nationalites — {selected.title()}",
                        labels={"country_iso": "Pays", "percentage": "% des reviewers"},
                        text="percentage",
                    )
                    fig.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
                    fig.update_layout(
                        template="plotly_dark",
                        paper_bgcolor="#0a192f",
                        plot_bgcolor="#0a192f",
                        font=dict(family="Inter", color="#ccd6f6"),
                        showlegend=False,
                        height=500,
                    )
                    st.plotly_chart(fig, use_container_width=True)

                    # Camembert
                    fig2 = px.pie(
                        top10, values="user_count", names="country_iso",
                        title=f"Repartition — {selected.title()}",
                        color_discrete_sequence=px.colors.sequential.Tealgrn,
                        hole=0.4,
                    )
                    fig2.update_layout(
                        template="plotly_dark",
                        paper_bgcolor="#0a192f",
                        font=dict(family="Inter", color="#ccd6f6"),
                        height=450,
                    )
                    st.plotly_chart(fig2, use_container_width=True)

                    # Tableau complet
                    st.markdown("### Tableau complet")
                    st.dataframe(
                        df.style.format({"percentage": "{:.1f}%"}).background_gradient(
                            subset=["percentage"], cmap="Greens"
                        ),
                        use_container_width=True,
                        hide_index=True,
                    )

            elif mode == "Global (toutes villes)":
                df = run_async(rank_nationalities_all_cities())
                if df.empty:
                    st.warning("Pas de donnees")
                else:
                    top15 = df.head(15)
                    fig = px.bar(
                        top15, x="country_iso", y="user_count",
                        color="percentage",
                        color_continuous_scale=["#112240", "#00AF87"],
                        title="Top 15 Nationalites (toutes villes)",
                        labels={"country_iso": "Pays", "user_count": "Nombre de reviewers"},
                        text="percentage",
                    )
                    fig.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
                    fig.update_layout(
                        template="plotly_dark",
                        paper_bgcolor="#0a192f",
                        plot_bgcolor="#0a192f",
                        font=dict(family="Inter", color="#ccd6f6"),
                        showlegend=False,
                        height=500,
                    )
                    st.plotly_chart(fig, use_container_width=True)

                    st.dataframe(
                        df.style.format({"percentage": "{:.1f}%"}).background_gradient(
                            subset=["percentage"], cmap="Greens"
                        ),
                        use_container_width=True,
                        hide_index=True,
                    )

            else:  # Comparatif cross-villes
                matrix = run_async(cross_city_matrix())
                if matrix.empty:
                    st.warning("Il faut au moins 2 villes scrapees")
                else:
                    fig = px.imshow(
                        matrix,
                        title="Heatmap Nationalites x Villes (%)",
                        color_continuous_scale="Tealgrn",
                        aspect="auto",
                        labels={"x": "Nationalite", "y": "Ville", "color": "%"},
                    )
                    fig.update_layout(
                        template="plotly_dark",
                        paper_bgcolor="#0a192f",
                        font=dict(family="Inter", color="#ccd6f6"),
                        height=400,
                    )
                    st.plotly_chart(fig, use_container_width=True)

                    st.markdown("### Matrice detaillee")
                    st.dataframe(matrix.style.background_gradient(cmap="Greens", axis=1), use_container_width=True)

    except Exception as e:
        st.error(f"Erreur : {e}")


# ============ Page: Exports ============
elif page == "📥 Exports":
    st.markdown("# 📥 Exporter les donnees")
    st.markdown("---")

    try:
        from scraper.services.aggregator import get_city_stats
        from scraper.services.exporter import export_city

        stats = run_async(get_city_stats())
        if stats.empty:
            st.info("Aucune donnee a exporter.")
        else:
            city_list = stats["city"].tolist()
            selected = st.selectbox("Ville a exporter", city_list)

            if st.button("📥 Generer les exports CSV", type="primary"):
                with st.spinner("Export en cours..."):
                    files = run_async(export_city(selected))

                st.success(f"{len(files)} fichiers exportes !")

                for name, path in files.items():
                    with open(path, "r", encoding="utf-8") as f:
                        content = f.read()
                    st.download_button(
                        label=f"📄 Telecharger {path.name}",
                        data=content,
                        file_name=path.name,
                        mime="text/csv",
                    )

    except Exception as e:
        st.error(f"Erreur : {e}")
