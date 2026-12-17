# Big Data & Statistical Customer Clustering (Go + Lean Python + DuckDB + Docker)

[![GitHub Repository](https://img.shields.io/badge/GitHub-UAS__Project__CLUSTERING__BIGData-181717?logo=github)](https://github.com/robyromadany127/UAS_Project_CLUSTERING_BIGData)

Sistem analitik Big Data dan klasterisasi pelanggan berbasis arsitektur poliglot hemat sumber daya (**Go 1.24 API Gateway + Embedded 4-Tab Dashboard**, **Lean Python Analytics Engine tanpa PyTorch/Spark**, dan **DuckDB + Polars + Apache Parquet**), dikerjakan untuk **UAS Big Data and Visualization (Kelompok 3: Clustering)** — Program Studi Magister Teknik Informatika, Universitas Pamulang.

## Fitur Utama
1. **Big Data Out-of-Core Ingestion**: Memproses **1.067.371** baris transaksi **UCI Online Retail II** (`data/online_retail_II.xlsx`) menggunakan **Polars (calamine)** + **Apache Parquet (ZSTD)** + **DuckDB SQL** menjadi **5.878** profil perilaku pelanggan unik (*Recency, Frequency, Monetary, Avg Order Value, Tenure, Basket Entropy, Avg Items/Order, Cancellation Rate*).
2. **Pra-Uji Statistika Multivariat**:
   - Uji Kecenderungan Klaster **Hopkins Statistic ($H = 0,8656 \pm 0,0043$)**
   - Uji Multikolinearitas **VIF (< 5)**, **KMO ($0,6693$)**, dan **Bartlett's Test ($\chi^2 = 13.674,54, p < 0,001$)**
   - Deteksi Outlier Multivariat **Mahalanobis Distance ($D^2$ vs $\chi^2$)**
   - Transformasi **Yeo-Johnson + RobustScaler** beserta uji normalitas Kolmogorov-Smirnov
3. **Komparasi 4 Paradigma Clustering & Bootstrap 95% CI**:
   - **Mini-Batch K-Means (`k-means++`)** — *Baseline Big Data* ($K=4$, Silhouette `0,2054`, Pseudo-F `1.676,26`, runtime `0,04s`)
   - **Bayesian Gaussian Mixture Model (Dirichlet Process)** + **GMM BIC/AIC** — *Probabilistik Statistik* (ARI `0,8323`)
   - **HDBSCAN** — *Modern Density-Based dengan deteksi noise eksplisit* (Silhouette inti `0,2433`, DBCV `0,1891`, ARI `0,8446`)
   - **UMAP + Leiden Graph Clustering** — *SOTA Manifold + Modularity Optimization* ($Q = 0,7641$, $K=7$)
4. **Validasi Statistik & XAI**: Gap Statistic, PERMANOVA ($F=333,75, R^2=0,4557, p=0,002$), **Kruskal-Wallis $H$ & Epsilon-Squared ($\varepsilon^2 \in [0,187, 0,640], p<0,001$)**, **Dunn's Post-Hoc (BH-FDR)**, serta **SHAP** via surrogate LightGBM (5-Fold CV F1 `0,9638`).
5. **Visualisasi 300 DPI + Dashboard Interaktif 4-Tab**: Disajikan melalui Go API Gateway (`17,9 MB` Docker image, `5,57 MiB` RAM live, cache hit `0,003 ms`).

## Menjalankan Proyek dengan Docker Compose
```bash
git clone https://github.com/robyromadany127/UAS_Project_CLUSTERING_BIGData.git
cd UAS_Project_CLUSTERING_BIGData

# Build & jalankan stack Go + Lean Python
docker compose up -d --build

# Jalankan pipeline penuh Big Data & Statistika + uji unit
docker compose exec analytics-engine python -m app.pipeline
docker compose exec analytics-engine python -m pytest -v
```

Buka browser ke **http://localhost:8098** untuk mengakses dashboard interaktif 4-Tab.
