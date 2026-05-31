import { useEffect, useMemo, useState } from "react";
import Papa from "papaparse";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
  AreaChart,
  Area,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import {
  BarChart3,
  Boxes,
  Database,
  FileText,
  Globe2,
  LayoutDashboard,
  Package,
  RefreshCcw,
  Search,
  ShoppingCart,
  Truck,
  Wallet,
} from "lucide-react";
import "./App.css";

const COMMANDES_FILE = "/data/Extraction commande client 2021-2025.csv";
const LIVRAISONS_FILE = "/data/Extraction livraison client 2021-2025.csv";

function loadCsv(filePath) {
  return new Promise((resolve, reject) => {
    Papa.parse(filePath, {
      download: true,
      header: true,
      skipEmptyLines: true,
      complete: (results) => resolve(results.data),
      error: reject,
    });
  });
}

function normalize(value) {
  return String(value || "")
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "");
}

function findColumn(data, keywords) {
  if (!data.length) return null;
  const columns = Object.keys(data[0]);

  return (
    columns.find((col) => {
      const n = normalize(col);
      return keywords.some((k) => n.includes(k));
    }) || null
  );
}

function parseNumber(value) {
  const cleaned = String(value || "")
    .replace(/\s/g, "")
    .replace(",", ".")
    .replace(/[^\d.-]/g, "");

  const n = Number(cleaned);
  return Number.isFinite(n) ? n : 0;
}

function formatNumber(value) {
  return new Intl.NumberFormat("fr-FR").format(Math.round(value || 0));
}

function formatMoney(value) {
  return `${formatNumber(value)} €`;
}

function extractYear(value) {
  const match = String(value || "").match(/20\d{2}/);
  return match ? match[0] : "Non défini";
}

function extractMonth(value) {
  const text = String(value || "");
  const year = extractYear(text);

  if (year === "Non défini") return "Non défini";

  const parts = text.split(/[\/\-. ]/).filter(Boolean);
  let month = "01";

  for (const p of parts) {
    const n = Number(p);
    if (n >= 1 && n <= 12 && String(p).length <= 2) {
      month = String(n).padStart(2, "0");
      break;
    }
  }

  return `${year}-${month}`;
}

function groupTop(data, column, limit = 8) {
  if (!column) return [];

  const map = {};

  data.forEach((row) => {
    const key = String(row[column] || "Non défini").trim() || "Non défini";
    map[key] = (map[key] || 0) + 1;
  });

  return Object.entries(map)
    .map(([name, value]) => ({ name, value }))
    .sort((a, b) => b.value - a.value)
    .slice(0, limit);
}

function groupByTime(data, column, mode = "year") {
  if (!column) return [];

  const map = {};

  data.forEach((row) => {
    const key = mode === "month" ? extractMonth(row[column]) : extractYear(row[column]);
    map[key] = (map[key] || 0) + 1;
  });

  return Object.entries(map)
    .map(([name, value]) => ({ name, value }))
    .sort((a, b) => {
      if (a.name === "Non défini") return 1;
      if (b.name === "Non défini") return -1;
      return a.name.localeCompare(b.name);
    });
}

function revenueByProduct(data, productColumn, priceColumn, quantityColumn, limit = 8) {
  if (!productColumn) return [];

  const map = {};

  data.forEach((row) => {
    const product = String(row[productColumn] || "Non défini").trim() || "Non défini";
    const price = priceColumn ? parseNumber(row[priceColumn]) : 0;
    const qty = quantityColumn ? parseNumber(row[quantityColumn]) : 1;
    const ca = price * (qty || 1);

    if (!map[product]) {
      map[product] = {
        name: product,
        chiffreAffaires: 0,
        commandes: 0,
      };
    }

    map[product].chiffreAffaires += ca;
    map[product].commandes += 1;
  });

  return Object.values(map)
    .sort((a, b) => b.chiffreAffaires - a.chiffreAffaires)
    .slice(0, limit);
}

function StatCard({ icon: Icon, label, value, help }) {
  return (
    <div className="stat-card">
      <div className="stat-icon">
        <Icon size={22} />
      </div>
      <div>
        <span>{label}</span>
        <strong>{value}</strong>
        <p>{help}</p>
      </div>
    </div>
  );
}

function Ranking({ title, data, valueLabel = "commandes" }) {
  return (
    <div className="panel ranking-panel">
      <div className="panel-header">
        <div>
          <h3>{title}</h3>
          <p>Classement automatique depuis les données CSV</p>
        </div>
      </div>

      <div className="ranking-list">
        {data.map((item, index) => (
          <div className="ranking-row" key={`${item.name}-${index}`}>
            <div className="rank-left">
              <span className="rank-number">#{index + 1}</span>
              <span className="rank-name">{item.name}</span>
            </div>
            <strong>
              {formatNumber(item.value)} {valueLabel}
            </strong>
          </div>
        ))}
      </div>
    </div>
  );
}

function DataTable({ data, title }) {
  const [query, setQuery] = useState("");

  const columns = data.length ? Object.keys(data[0]).slice(0, 8) : [];

  const filtered = useMemo(() => {
    if (!query.trim()) return data;

    return data.filter((row) =>
      Object.values(row).some((v) =>
        String(v || "").toLowerCase().includes(query.toLowerCase())
      )
    );
  }, [data, query]);

  return (
    <div className="panel table-panel">
      <div className="panel-header table-header">
        <div>
          <h3>{title}</h3>
          <p>Aperçu des données avec recherche dynamique</p>
        </div>

        <div className="search-box">
          <Search size={18} />
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Rechercher client, produit, pays..."
          />
        </div>
      </div>

      <div className="table-meta">
        <span>{formatNumber(filtered.length)} lignes</span>
        <span>{columns.length} colonnes affichées</span>
      </div>

      <div className="table-wrapper">
        <table>
          <thead>
            <tr>
              {columns.map((c) => (
                <th key={c}>{c}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {filtered.slice(0, 12).map((row, i) => (
              <tr key={i}>
                {columns.map((c) => (
                  <td key={c}>{String(row[c] || "").slice(0, 45)}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default function App() {
  const [commandes, setCommandes] = useState([]);
  const [livraisons, setLivraisons] = useState([]);
  const [activeTable, setActiveTable] = useState("commandes");
  const [loading, setLoading] = useState(true);

  const loadData = async () => {
    setLoading(true);
    const commandesData = await loadCsv(COMMANDES_FILE);
    const livraisonsData = await loadCsv(LIVRAISONS_FILE);
    setCommandes(commandesData);
    setLivraisons(livraisonsData);
    setLoading(false);
  };

  useEffect(() => {
    loadData();
  }, []);

  const columns = useMemo(() => {
    return {
      product: findColumn(commandes, ["article", "produit", "product", "reference", "num"]),
      country: findColumn(commandes, ["pays", "region", "country", "ville", "zone"]),
      price: findColumn(commandes, ["prix", "price", "vente", "montant", "amount"]),
      quantity: findColumn(commandes, ["qte", "quantite", "quantity", "qty"]),
      date: findColumn(commandes, ["date", "enregistrement", "commande", "creation"]),
      client: findColumn(commandes, ["client", "customer", "code client"]),
    };
  }, [commandes]);

  const analytics = useMemo(() => {
    let totalRevenue = 0;
    let totalQuantity = 0;

    commandes.forEach((row) => {
      const price = columns.price ? parseNumber(row[columns.price]) : 0;
      const qty = columns.quantity ? parseNumber(row[columns.quantity]) : 1;

      totalRevenue += price * (qty || 1);
      totalQuantity += qty || 0;
    });

    return {
      totalRevenue,
      totalQuantity,
      topProducts: groupTop(commandes, columns.product, 8),
      topCountries: groupTop(commandes, columns.country, 8),
      topClients: groupTop(commandes, columns.client, 8),
      revenueProducts: revenueByProduct(
        commandes,
        columns.product,
        columns.price,
        columns.quantity,
        8
      ),
      byYear: groupByTime(commandes, columns.date, "year"),
      byMonth: groupByTime(commandes, columns.date, "month").slice(-12),
      comparison: [
        { name: "Commandes", value: commandes.length },
        { name: "Livraisons", value: livraisons.length },
      ],
    };
  }, [commandes, livraisons, columns]);

  const tableData = activeTable === "commandes" ? commandes : livraisons;

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="logo">
          <div className="logo-box">
            <BarChart3 size={24} />
          </div>
          <div>
            <h2>BigData GE</h2>
            <p>Sales Intelligence</p>
          </div>
        </div>

        <nav>
          <a href="#overview">
            <LayoutDashboard size={18} />
            Overview
          </a>
          <a href="#products">
            <Package size={18} />
            Produits
          </a>
          <a href="#geo">
            <Globe2 size={18} />
            Pays & régions
          </a>
          <a href="#time">
            <BarChart3 size={18} />
            Timing
          </a>
          <a href="#data">
            <FileText size={18} />
            Données
          </a>
        </nav>
      </aside>

      <main className="content">
        <header className="topbar">
          <div>
            <p className="eyebrow">Dashboard Big Data</p>
            <h1>Sales Analytics</h1>
            <span>
              Analyse professionnelle des commandes, livraisons, produits,
              pays clients et chiffre d’affaires.
            </span>
          </div>

          <button onClick={loadData}>
            <RefreshCcw size={18} />
            Actualiser
          </button>
        </header>

        {loading ? (
          <div className="loading">Chargement des fichiers CSV...</div>
        ) : (
          <>
            <section className="kpi-grid" id="overview">
              <StatCard
                icon={ShoppingCart}
                label="Commandes"
                value={formatNumber(commandes.length)}
                help="Total des commandes historiques"
              />
              <StatCard
                icon={Truck}
                label="Livraisons"
                value={formatNumber(livraisons.length)}
                help="Total des livraisons historiques"
              />
              <StatCard
                icon={Wallet}
                label="Chiffre d’affaires"
                value={formatMoney(analytics.totalRevenue)}
                help="Prix de vente × quantité"
              />
              <StatCard
                icon={Boxes}
                label="Quantités"
                value={formatNumber(analytics.totalQuantity)}
                help="Quantités commandées"
              />
            </section>

            <section className="grid-two">
              <div className="panel">
                <div className="panel-header">
                  <div>
                    <h3>Commandes vs Livraisons</h3>
                    <p>Comparaison du volume global</p>
                  </div>
                </div>
                <ResponsiveContainer width="100%" height={300}>
                  <BarChart data={analytics.comparison}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="name" />
                    <YAxis />
                    <Tooltip />
                    <Bar dataKey="value" radius={[8, 8, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>

              <div className="panel">
                <div className="panel-header">
                  <div>
                    <h3>Répartition des données</h3>
                    <p>Part commandes / livraisons</p>
                  </div>
                </div>
                <ResponsiveContainer width="100%" height={300}>
                  <PieChart>
                    <Pie
                      data={analytics.comparison}
                      dataKey="value"
                      nameKey="name"
                      outerRadius={105}
                      label
                    >
                      <Cell />
                      <Cell />
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </section>

            <section className="section" id="products">
              <div className="section-title">
                <h2>Produits et chiffre d’affaires</h2>
                <p>Identifier les produits qui se vendent le plus et ceux qui génèrent le plus de revenus.</p>
              </div>

              <div className="grid-two">
                <div className="panel">
                  <div className="panel-header">
                    <div>
                      <h3>Produits les plus commandés</h3>
                      <p>Top articles par nombre de commandes</p>
                    </div>
                  </div>

                  <ResponsiveContainer width="100%" height={360}>
                    <BarChart data={analytics.topProducts} layout="vertical">
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis type="number" />
                      <YAxis dataKey="name" type="category" width={150} />
                      <Tooltip />
                      <Bar dataKey="value" radius={[0, 8, 8, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>

                <div className="panel">
                  <div className="panel-header">
                    <div>
                      <h3>CA par produit</h3>
                      <p>Produits les plus rentables</p>
                    </div>
                  </div>

                  <ResponsiveContainer width="100%" height={360}>
                    <BarChart data={analytics.revenueProducts} layout="vertical">
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis type="number" />
                      <YAxis dataKey="name" type="category" width={150} />
                      <Tooltip formatter={(value) => formatMoney(value)} />
                      <Bar dataKey="chiffreAffaires" radius={[0, 8, 8, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </section>

            <section className="section" id="geo">
              <div className="section-title">
                <h2>Analyse géographique</h2>
                <p>Les pays et régions où la demande client est la plus forte.</p>
              </div>

              <div className="grid-two">
                <Ranking
                  title="Top pays / régions"
                  data={analytics.topCountries}
                  valueLabel="commandes"
                />

                <Ranking
                  title="Top clients"
                  data={analytics.topClients}
                  valueLabel="commandes"
                />
              </div>
            </section>

            <section className="section" id="time">
              <div className="section-title">
                <h2>Évolution temporelle</h2>
                <p>Suivi des commandes par année et par mois.</p>
              </div>

              <div className="grid-two">
                <div className="panel">
                  <div className="panel-header">
                    <div>
                      <h3>Commandes par année</h3>
                      <p>Analyse annuelle</p>
                    </div>
                  </div>

                  <ResponsiveContainer width="100%" height={320}>
                    <AreaChart data={analytics.byYear}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="name" />
                      <YAxis />
                      <Tooltip />
                      <Area type="monotone" dataKey="value" />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>

                <div className="panel">
                  <div className="panel-header">
                    <div>
                      <h3>Commandes par mois</h3>
                      <p>Derniers mois détectés</p>
                    </div>
                  </div>

                  <ResponsiveContainer width="100%" height={320}>
                    <AreaChart data={analytics.byMonth}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="name" />
                      <YAxis />
                      <Tooltip />
                      <Area type="monotone" dataKey="value" />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </section>

            <section className="section" id="data">
              <div className="section-title with-tabs">
                <div>
                  <h2>Données détaillées</h2>
                  <p>Table filtrable pour consulter les fichiers CSV.</p>
                </div>

                <div className="tabs">
                  <button
                    className={activeTable === "commandes" ? "active" : ""}
                    onClick={() => setActiveTable("commandes")}
                  >
                    Commandes
                  </button>
                  <button
                    className={activeTable === "livraisons" ? "active" : ""}
                    onClick={() => setActiveTable("livraisons")}
                  >
                    Livraisons
                  </button>
                </div>
              </div>

              <DataTable
                title={activeTable === "commandes" ? "Fichier commandes" : "Fichier livraisons"}
                data={tableData}
              />
            </section>

            <section className="section">
              <div className="architecture-card">
                <div>
                  <h2>Architecture Big Data</h2>
                  <p>
                    CSV historiques → Python ingestion → Cassandra cluster → MinIO storage → React dashboard
                  </p>
                </div>

                <div className="architecture-items">
                  <span>
                    <FileText size={18} />
                    CSV
                  </span>
                  <span>
                    <Database size={18} />
                    Cassandra
                  </span>
                  <span>
                    <Boxes size={18} />
                    MinIO
                  </span>
                  <span>
                    <BarChart3 size={18} />
                    React
                  </span>
                </div>
              </div>
            </section>
          </>
        )}
      </main>
    </div>
  );
}