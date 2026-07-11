import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.io as pio

# ==========================================
# 1. KONFIGURASI HALAMAN & TEMA
# ==========================================
st.set_page_config(
    page_title="Dashboard Limbah Makanan Global",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
    <style>
    .main { padding: 0rem 1rem; }
    
    [data-testid="stMetric"] {
        background-color: rgba(255, 255, 255, 0.05);
        border: 1px solid rgba(255, 255, 255, 0.1);
        padding: 15px;
        border-radius: 12px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
        transition: transform 0.2s ease;
    }
    [data-testid="stMetric"]:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 16px rgba(0, 0, 0, 0.25);
    }
    [data-testid="stMetricLabel"] { font-size: 0.85rem !important; opacity: 0.75; }
    [data-testid="stMetricValue"] { font-size: 1.4rem !important; font-weight: 700 !important; }
    [data-testid="stMetricDelta"] svg { display: none; }

    h1 { color: #4DA6FF; text-align: center; padding: 20px 0; }
    h2 { border-bottom: 2px solid #4DA6FF; padding-bottom: 10px; }

    [data-testid="stSidebar"] { background-color: rgba(0, 0, 0, 0.15); }
    [data-testid="stTab"] { font-weight: 600; }
    </style>
""", unsafe_allow_html=True)

pio.templates.default = "plotly_dark"

def dark_layout(**kwargs):
    base = dict(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(color='#CCCCCC'),
    )
    base.update(kwargs)
    return base

# ==========================================
# 2. PENGOLAHAN DATA
# ==========================================
@st.cache_data
def load_data():
    df = pd.read_csv('global_food_wastage_dataset.csv')
    return df

@st.cache_data
def process_data(df):
    df = df.copy()
    df.columns = df.columns.str.strip()

    required_columns = [
        'Country', 'Year', 'Food Category',
        'Total Waste (Tons)', 'Economic Loss (Million $)', 'Household Waste (%)'
    ]
    missing_columns = [col for col in required_columns if col not in df.columns]
    if missing_columns:
        raise ValueError(f"Kolom tidak ditemukan: {missing_columns}")

    numeric_columns = ['Total Waste (Tons)', 'Economic Loss (Million $)', 'Household Waste (%)']
    for col in numeric_columns:
        df[col] = pd.to_numeric(df[col], errors='coerce')

    df['Year'] = pd.to_numeric(df['Year'], errors='coerce')
    df = df.dropna(subset=required_columns)

    # Deduplikasi & Agregasi per Country + Year + Food Category
    # Menggunakan max() untuk mengambil nilai terbesar dari baris duplikat
    df = df.groupby(
        ['Country', 'Year', 'Food Category'], as_index=False
    ).agg({
        'Total Waste (Tons)': 'max',
        'Economic Loss (Million $)': 'max',
        'Household Waste (%)': 'max',
    })

    df['Year'] = df['Year'].astype(int)
    df = df.drop_duplicates(subset=['Country', 'Year', 'Food Category'])
    return df

# ==========================================
# 3. ANTARMUKA DASHBOARD
# ==========================================
try:
    raw_df = load_data()
    df = process_data(raw_df)

    st.title("🌍 Dashboard Analisis Limbah Makanan Global")
    st.markdown("### Visualisasi Interaktif Data Food Wastage di Berbagai Negara")

    with st.expander("📌 Catatan Metodologi Pengolahan Data"):
        st.info("""
        Terdapat beberapa baris data yang berulang pada dataset awal untuk kombinasi Negara, Tahun,
        dan Kategori Makanan yang sama. Untuk mengatasi hal tersebut, dilakukan proses **deduplikasi**
        dengan mengambil nilai tertinggi (max) dari setiap baris duplikat:

        - **Total Waste (Tons)** → diambil nilai tertinggi (max)
        - **Economic Loss (Million $)** → diambil nilai tertinggi (max)
        - **Household Waste (%)** → diambil nilai tertinggi (max)

        **Catatan:** Variabel Populasi dan Limbah per Kapita tidak digunakan karena angka populasi
        pada data sumber bersifat acak dan tidak akurat secara demografis.
        """)
    st.markdown("---")

    # ================= SIDEBAR GLOBAL =================
    st.sidebar.header("🔍 Filter Global")
    st.sidebar.markdown("*Filter ini berlaku untuk Tab Global, Tren, dan Ekonomi*")
    st.sidebar.markdown("---")

    years      = sorted(df['Year'].dropna().unique())
    countries  = sorted(df['Country'].unique())
    categories = sorted(df['Food Category'].unique())

    def reset_filters():
        st.session_state['filter_tahun']    = years
        st.session_state['filter_negara']   = countries
        st.session_state['filter_kategori'] = categories

    st.sidebar.button("🔄 Reset Semua Filter", on_click=reset_filters, use_container_width=True)
    st.sidebar.markdown("---")

    selected_years      = st.sidebar.multiselect("Pilih Tahun:",            options=years,      default=years,      key="filter_tahun")
    selected_countries  = st.sidebar.multiselect("Pilih Negara:",           options=countries,  default=countries,  key="filter_negara")
    selected_categories = st.sidebar.multiselect("Pilih Kategori Makanan:", options=categories, default=categories, key="filter_kategori")

    # Data hasil filter global
    filtered_df = df[
        (df['Year'].isin(selected_years)) &
        (df['Country'].isin(selected_countries)) &
        (df['Food Category'].isin(selected_categories))
    ].copy()

    st.sidebar.markdown("---")
    st.sidebar.markdown("### 📊 Info Dataset")
    st.sidebar.info(f"""
    **Total Data Asli:** {len(raw_df):,} baris
    **Setelah Deduplikasi:** {len(df):,} baris
    **Data Terfilter:** {len(filtered_df):,} baris
    **Jumlah Negara:** {df['Country'].nunique()}
    **Rentang Tahun:** {int(df['Year'].min())} – {int(df['Year'].max())}
    """)

    if len(filtered_df) == 0:
        st.warning("⚠️ Tidak ada data yang sesuai dengan filter. Silakan ubah filter di sidebar.")
        st.stop()

    # ================= METRIKS UTAMA (GLOBAL) =================
    st.markdown("## 📈 Ringkasan Statistik Utama")

    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        st.metric("Total Limbah",         f"{filtered_df['Total Waste (Tons)'].sum():,.0f} Ton")
    with col2:
        st.metric("Kerugian Ekonomi",     f"${filtered_df['Economic Loss (Million $)'].sum():,.0f}M")
    with col3:
        st.metric("Rata-rata Limbah",     f"{filtered_df['Total Waste (Tons)'].mean():,.0f} Ton")
    with col4:
        st.metric("Limbah Rumah Tangga",  f"{filtered_df['Household Waste (%)'].mean():.1f}%")
    with col5:
        st.metric("Cakupan Data",         f"{filtered_df['Country'].nunique()} Negara")

    st.markdown("---")

    # ================= TABS =================
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "🌍 Analisis Global", "📊 Per Negara", "📅 Tren Waktu", "💰 Analisis Ekonomi", "📋 Data Hasil Olahan"
    ])

    # ──────────────────────────────────────────
    # TAB 1: ANALISIS GLOBAL
    # ──────────────────────────────────────────
    with tab1:
        st.markdown("## 🌍 Analisis Limbah Makanan Global")


        country_data = filtered_df.groupby('Country', as_index=False).agg({
            'Total Waste (Tons)': 'sum',
            'Economic Loss (Million $)': 'sum',
            'Household Waste (%)': 'mean'
        })

        # Peta Choropleth
        st.markdown("### 🗺️ Peta Sebaran Total Limbah Makanan")
        fig_map = px.choropleth(
            country_data,
            locations='Country', locationmode='country names',
            color='Total Waste (Tons)',
            hover_name='Country',
            hover_data={
                'Total Waste (Tons)': ':,.0f',
                'Household Waste (%)': ':.1f'
            },
            labels={
                'Total Waste (Tons)': 'Total Limbah (Ton)',
                'Household Waste (%)': 'Limbah Rumah Tangga (%)'
            },
            color_continuous_scale='Oranges'
        )
        fig_map.update_layout(**dark_layout(height=500, margin=dict(t=20, b=20, l=0, r=0)))
        st.plotly_chart(fig_map, use_container_width=True)

        st.markdown("---")
        col1, col2 = st.columns(2)

        with col1:
            st.markdown("### Top 10 Negara dengan Limbah Terbanyak")
            top_waste = country_data.sort_values('Total Waste (Tons)', ascending=False).head(10)

            fig_country = px.bar(
                top_waste, x='Total Waste (Tons)', y='Country', orientation='h',
                color='Total Waste (Tons)', color_continuous_scale='Oranges',
                text='Total Waste (Tons)'
            )
            fig_country.update_traces(texttemplate='%{text:,.0f} Ton', textposition='outside', cliponaxis=False)
            fig_country.update_layout(**dark_layout(showlegend=False, height=400, margin=dict(t=20, r=100)))
            fig_country.update_xaxes(range=[0, top_waste['Total Waste (Tons)'].max() * 1.15], showticklabels=False, title="")
            fig_country.update_yaxes(autorange="reversed", title="")
            st.plotly_chart(fig_country, use_container_width=True)

        with col2:
            st.markdown("### Total Limbah berdasarkan Kategori Makanan")
            category_waste = filtered_df.groupby('Food Category', as_index=False)['Total Waste (Tons)'].sum()
            category_waste = category_waste.sort_values('Total Waste (Tons)', ascending=True)

            fig_category = px.bar(
                category_waste, x='Total Waste (Tons)', y='Food Category', orientation='h',
                color='Food Category', color_discrete_sequence=px.colors.qualitative.Pastel,
                text='Total Waste (Tons)'
            )
            fig_category.update_traces(texttemplate='%{text:,.0f} Ton', textposition='outside', cliponaxis=False)
            fig_category.update_layout(**dark_layout(showlegend=False, height=400, margin=dict(t=20, r=100)))
            fig_category.update_xaxes(range=[0, category_waste['Total Waste (Tons)'].max() * 1.15], showticklabels=False, title="")
            fig_category.update_yaxes(autorange="reversed", title="")
            st.plotly_chart(fig_category, use_container_width=True)

        st.markdown("---")
        st.markdown("### 🏠 10 Negara dengan Persentase Limbah Rumah Tangga Tertinggi")
        top_household = country_data.sort_values('Household Waste (%)', ascending=False).head(10)
        fig_household = px.bar(
            top_household, x='Country', y='Household Waste (%)',
            color='Household Waste (%)', color_continuous_scale='Purples', text_auto='.1f'
        )
        fig_household.update_layout(**dark_layout(height=400, margin=dict(t=20)))
        st.plotly_chart(fig_household, use_container_width=True)

    # ──────────────────────────────────────────
    # TAB 2: PER NEGARA (filter SENDIRI)
    # ──────────────────────────────────────────
    with tab2:
        st.markdown("## 📊 Analisis Per Negara")

        # Filter khusus Tab Per Negara (tidak bergantung pada sidebar global)
        col_f1, col_f2 = st.columns([1, 2])
        with col_f1:
            selected_country = st.selectbox(
                "🌏 Pilih Negara:",
                options=sorted(df['Country'].unique())
            )
        with col_f2:
            selected_years_negara = st.multiselect(
                "📅 Pilih Tahun (Per Negara):",
                options=years,
                default=years,
                key="filter_tahun_negara"
            )

        # Data khusus negara terpilih (pakai filter sendiri, bukan global)
        country_df = df[
            (df['Country'] == selected_country) &
            (df['Year'].isin(selected_years_negara))
        ].copy()

        if len(country_df) == 0:
            st.warning("⚠️ Tidak ada data untuk negara dan tahun yang dipilih.")
            st.stop()

        st.markdown("---")

        # Metrics
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total Limbah",         f"{country_df['Total Waste (Tons)'].sum():,.0f} Ton")
        c2.metric("Kerugian Ekonomi",     f"${country_df['Economic Loss (Million $)'].sum():,.0f}M")
        c3.metric("Jumlah Kategori",      f"{country_df['Food Category'].nunique()}")
        c4.metric("Limbah Rumah Tangga",  f"{country_df['Household Waste (%)'].mean():.1f}%")

        st.markdown("---")
        col1, col2 = st.columns(2)

        with col1:
            st.markdown(f"### Distribusi Kategori Makanan")
            cat_country = country_df.groupby('Food Category', as_index=False)['Total Waste (Tons)'].sum()
            fig_cc = px.pie(
                cat_country, values='Total Waste (Tons)', names='Food Category',
                hole=0.4, color_discrete_sequence=px.colors.qualitative.Pastel
            )
            fig_cc.update_layout(**dark_layout(height=400, margin=dict(t=20)))
            st.plotly_chart(fig_cc, use_container_width=True)

        with col2:
            st.markdown(f"### Tren Total Limbah Tahunan")
            trend_country = country_df.groupby('Year', as_index=False)['Total Waste (Tons)'].sum()
            fig_ct = px.line(trend_country, x='Year', y='Total Waste (Tons)', markers=True)
            fig_ct.update_traces(line_color='#FFA15A', line_width=4, marker_size=10)
            fig_ct.update_layout(**dark_layout(height=400, margin=dict(t=20)))
            st.plotly_chart(fig_ct, use_container_width=True)

        # ✅ BARU: Tren Per Kategori untuk negara terpilih
        st.markdown("---")
        st.markdown(f"### 📊 Tren Limbah per Kategori Makanan")

        trend_per_cat = country_df.groupby(['Year', 'Food Category'], as_index=False)['Total Waste (Tons)'].sum()
        trend_per_cat = trend_per_cat.sort_values('Year')

        fig_trend_cat = px.line(
            trend_per_cat,
            x='Year', y='Total Waste (Tons)', color='Food Category',
            markers=True,
            color_discrete_sequence=px.colors.qualitative.Pastel,
            labels={'Total Waste (Tons)': 'Total Limbah (Ton)'}
        )
        fig_trend_cat.update_traces(line_width=3, marker_size=8)
        fig_trend_cat.update_layout(**dark_layout(height=450, margin=dict(t=20)))
        st.plotly_chart(fig_trend_cat, use_container_width=True)

    # ──────────────────────────────────────────
    # TAB 3: TREN WAKTU
    # ──────────────────────────────────────────
    with tab3:
        st.markdown("## 📅 Analisis Tren Waktu Global")

        # Filter mandiri Tab 3
        col_f1, col_f2, col_f3 = st.columns(3)
        with col_f1:
            selected_years_tren = st.multiselect(
                "📅 Pilih Tahun:",
                options=years,
                default=years,
                key="filter_tahun_tren"
            )
        with col_f2:
            selected_countries_tren = st.multiselect(
                "🌏 Pilih Negara:",
                options=countries,
                default=countries,
                key="filter_negara_tren"
            )
        with col_f3:
            selected_categories_tren = st.multiselect(
                "🍽️ Pilih Kategori:",
                options=categories,
                default=categories,
                key="filter_kategori_tren"
            )

        tren_df = df[
            (df['Year'].isin(selected_years_tren)) &
            (df['Country'].isin(selected_countries_tren)) &
            (df['Food Category'].isin(selected_categories_tren))
        ].copy()

        if len(tren_df) == 0:
            st.warning("⚠️ Tidak ada data yang sesuai dengan filter. Silakan ubah filter di atas.")
            st.stop()


        st.markdown("---")

        col1, col2 = st.columns(2)

        with col1:
            st.markdown("### Tren Total Limbah")
            yearly_waste = tren_df.groupby('Year', as_index=False)['Total Waste (Tons)'].sum()
            if len(yearly_waste) > 1:
                growth = ((yearly_waste['Total Waste (Tons)'].iloc[-1] - yearly_waste['Total Waste (Tons)'].iloc[0])
                          / yearly_waste['Total Waste (Tons)'].iloc[0] * 100)

            fig_yw = px.line(yearly_waste, x='Year', y='Total Waste (Tons)', markers=True)
            fig_yw.update_traces(line_color='#FF9F43', line_width=4, marker_size=10)
            fig_yw.update_layout(**dark_layout(height=400, margin=dict(t=20)))
            st.plotly_chart(fig_yw, use_container_width=True)

        with col2:
            st.markdown("### Tren Kerugian Ekonomi")
            yearly_loss = tren_df.groupby('Year', as_index=False)['Economic Loss (Million $)'].sum()
            if len(yearly_loss) > 1:
                loss_growth = ((yearly_loss['Economic Loss (Million $)'].iloc[-1] - yearly_loss['Economic Loss (Million $)'].iloc[0])
                               / yearly_loss['Economic Loss (Million $)'].iloc[0] * 100)

            fig_yl = px.line(yearly_loss, x='Year', y='Economic Loss (Million $)', markers=True)
            fig_yl.update_traces(line_color='#FF4757', line_width=4, marker_size=10)
            fig_yl.update_layout(**dark_layout(height=400, margin=dict(t=20)))
            st.plotly_chart(fig_yl, use_container_width=True)

        st.markdown("---")
        st.markdown("### 📊 Tren Limbah per Kategori Makanan")

        yearly_category = tren_df.groupby(['Year', 'Food Category'], as_index=False)['Total Waste (Tons)'].sum()
        yearly_category = yearly_category.sort_values('Year')

        fig_category_trend = px.line(
            yearly_category, x='Year', y='Total Waste (Tons)',
            color='Food Category', markers=True,
            color_discrete_sequence=px.colors.qualitative.Pastel,
            labels={'Total Waste (Tons)': 'Total Limbah (Ton)'}
        )
        fig_category_trend.update_traces(line_width=3, marker_size=8)
        fig_category_trend.update_layout(**dark_layout(height=500, margin=dict(t=20)))
        st.plotly_chart(fig_category_trend, use_container_width=True)

        st.markdown("---")
        st.markdown("### 📈 Tren Limbah - Top 10 Negara")

        top10_countries = (
            tren_df.groupby('Country')['Total Waste (Tons)'].sum()
            .nlargest(10).index
        )
        trend_top10 = (
            tren_df[tren_df['Country'].isin(top10_countries)]
            .groupby(['Country', 'Year'], as_index=False)['Total Waste (Tons)']
            .sum()
        )
        fig_top10 = px.line(
            trend_top10, x='Year', y='Total Waste (Tons)', color='Country',
            markers=True, labels={'Total Waste (Tons)': 'Total Limbah (Ton)'}
        )
        fig_top10.update_traces(line_width=2.5, marker_size=7)
        fig_top10.update_layout(**dark_layout(height=500, margin=dict(t=20)))
        st.plotly_chart(fig_top10, use_container_width=True)

    # ──────────────────────────────────────────
    # TAB 4: ANALISIS EKONOMI
    # ──────────────────────────────────────────
    with tab4:
        st.markdown("## 💰 Analisis Ekonomi")

        # Filter mandiri Tab 4
        col_f1, col_f2 = st.columns(2)
        with col_f1:
            selected_years_ekonomi = st.multiselect(
                "📅 Pilih Tahun:",
                options=years,
                default=years,
                key="filter_tahun_ekonomi"
            )
        with col_f2:
            selected_countries_ekonomi = st.multiselect(
                "🌏 Pilih Negara:",
                options=countries,
                default=countries,
                key="filter_negara_ekonomi"
            )

        ekonomi_df = df[
            (df['Year'].isin(selected_years_ekonomi)) &
            (df['Country'].isin(selected_countries_ekonomi))
        ].copy()

        if len(ekonomi_df) == 0:
            st.warning("⚠️ Tidak ada data yang sesuai dengan filter. Silakan ubah filter di atas.")
            st.stop()


        st.markdown("---")

        scatter_data = ekonomi_df.groupby('Country', as_index=False).agg({
            'Total Waste (Tons)': 'sum',
            'Economic Loss (Million $)': 'sum',
            'Household Waste (%)': 'mean'
        })

        col1, col2 = st.columns(2)

        with col1:
            st.markdown("### Hubungan Limbah vs Kerugian Ekonomi")

            fig_scatter = px.scatter(
                scatter_data,
                x='Total Waste (Tons)', y='Economic Loss (Million $)',
                color='Country', size='Household Waste (%)', hover_name='Country',
                labels={
                    'Total Waste (Tons)': 'Total Limbah (Ton)',
                    'Economic Loss (Million $)': 'Kerugian Ekonomi ($M)'
                }
            )
            fig_scatter.update_layout(**dark_layout(height=450, showlegend=False, margin=dict(t=20)))
            st.plotly_chart(fig_scatter, use_container_width=True)

        with col2:
            st.markdown("### Top 10 Kerugian Ekonomi Terbesar")

            top_loss = scatter_data.sort_values('Economic Loss (Million $)', ascending=False).head(10)

            fig_top_loss = px.bar(
                top_loss, x='Economic Loss (Million $)', y='Country', orientation='h',
                # ✅ FIX: Ganti Greens → Reds (kerugian = merah)
                color='Economic Loss (Million $)', color_continuous_scale='Reds',
                text='Economic Loss (Million $)'
            )
            fig_top_loss.update_traces(
                texttemplate='$%{text:,.0f}M',
                textposition='outside',
                cliponaxis=False,
                hovertemplate="<b>%{y}</b><br>Kerugian: $%{x:,.0f}M<extra></extra>"
            )
            fig_top_loss.update_layout(**dark_layout(showlegend=False, height=450, margin=dict(t=20, r=100)))
            fig_top_loss.update_xaxes(range=[0, top_loss['Economic Loss (Million $)'].max() * 1.15], showticklabels=False, title="")
            fig_top_loss.update_yaxes(autorange="reversed", title="")
            st.plotly_chart(fig_top_loss, use_container_width=True)

    # ──────────────────────────────────────────
    # TAB 5: DATA HASIL OLAHAN
    # ──────────────────────────────────────────
    with tab5:
        st.markdown("## 📋 Data Hasil Olahan dan Ekspor")

        display_df = filtered_df.copy()
        st.dataframe(display_df, use_container_width=True, height=400)

        st.markdown("---")
        st.markdown("### 💾 Unduh Data")
        col_csv, col_excel = st.columns(2)

        with col_csv:
            csv = display_df.to_csv(index=False).encode('utf-8')
            st.download_button("📥 Download CSV", data=csv, file_name='food_wastage_clean.csv', mime='text/csv')

        with col_excel:
            from io import BytesIO
            buffer = BytesIO()
            with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
                display_df.to_excel(writer, index=False, sheet_name='Food Wastage')
            st.download_button("📥 Download Excel", data=buffer.getvalue(), file_name='food_wastage_clean.xlsx',
                               mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

except FileNotFoundError:
    st.error("❌ File dataset tidak ditemukan. Pastikan file CSV bernama 'global_food_wastage_dataset.csv' berada di direktori yang sama dengan app.py.")
except Exception as e:
    st.error(f"❌ Terjadi kesalahan: {str(e)}")
    st.exception(e)