import React, { useState, useEffect } from 'react';
import axios from 'axios';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ReferenceLine,
  ResponsiveContainer,
} from 'recharts';

const API = 'http://localhost:8000/api';

const styles = {
  app: {
    backgroundColor: '#0d1117',
    minHeight: '100vh',
    color: '#c9d1d9',
    fontFamily: "'Segoe UI', system-ui, sans-serif",
    padding: '32px',
  },
  header: {
    marginBottom: '32px',
  },
  title: {
    fontSize: '28px',
    fontWeight: '700',
    color: '#f0f6fc',
    margin: 0,
  },
  subtitle: {
    fontSize: '14px',
    color: '#8b949e',
    marginTop: '6px',
  },
  card: {
    backgroundColor: '#161b22',
    border: '1px solid #30363d',
    borderRadius: '8px',
    padding: '24px',
    marginBottom: '24px',
  },
  cardTitle: {
    fontSize: '16px',
    fontWeight: '600',
    color: '#f0f6fc',
    marginBottom: '16px',
    marginTop: 0,
  },
  formGrid: {
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
    gap: '16px',
    marginBottom: '20px',
  },
  fieldGroup: {
    display: 'flex',
    flexDirection: 'column',
    gap: '6px',
  },
  label: {
    fontSize: '13px',
    color: '#8b949e',
    fontWeight: '500',
  },
  input: {
    backgroundColor: '#0d1117',
    border: '1px solid #30363d',
    borderRadius: '6px',
    color: '#c9d1d9',
    padding: '8px 12px',
    fontSize: '14px',
    outline: 'none',
  },
  select: {
    backgroundColor: '#0d1117',
    border: '1px solid #30363d',
    borderRadius: '6px',
    color: '#c9d1d9',
    padding: '8px 12px',
    fontSize: '14px',
    outline: 'none',
    cursor: 'pointer',
  },
  button: {
    backgroundColor: '#238636',
    border: '1px solid #2ea043',
    borderRadius: '6px',
    color: '#ffffff',
    padding: '10px 24px',
    fontSize: '14px',
    fontWeight: '600',
    cursor: 'pointer',
    transition: 'background-color 0.2s',
  },
  buttonDisabled: {
    backgroundColor: '#1a3a22',
    border: '1px solid #2ea043',
    borderRadius: '6px',
    color: '#6e8f74',
    padding: '10px 24px',
    fontSize: '14px',
    fontWeight: '600',
    cursor: 'not-allowed',
  },
  metricsGrid: {
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))',
    gap: '16px',
  },
  metricCard: {
    backgroundColor: '#0d1117',
    border: '1px solid #30363d',
    borderRadius: '6px',
    padding: '16px',
    textAlign: 'center',
  },
  metricValue: {
    fontSize: '28px',
    fontWeight: '700',
    marginBottom: '4px',
  },
  metricLabel: {
    fontSize: '12px',
    color: '#8b949e',
    textTransform: 'uppercase',
    letterSpacing: '0.5px',
  },
  positive: { color: '#3fb950' },
  negative: { color: '#f85149' },
  neutral: { color: '#58a6ff' },
  table: {
    width: '100%',
    borderCollapse: 'collapse',
    fontSize: '13px',
  },
  th: {
    textAlign: 'left',
    padding: '10px 12px',
    borderBottom: '1px solid #30363d',
    color: '#8b949e',
    fontWeight: '500',
    fontSize: '12px',
    textTransform: 'uppercase',
    letterSpacing: '0.5px',
  },
  td: {
    padding: '10px 12px',
    borderBottom: '1px solid #21262d',
    color: '#c9d1d9',
  },
  badge: {
    display: 'inline-block',
    padding: '2px 8px',
    borderRadius: '4px',
    fontSize: '12px',
    fontWeight: '600',
  },
  buyBadge: {
    backgroundColor: '#1a3a22',
    color: '#3fb950',
    border: '1px solid #2ea043',
  },
  sellBadge: {
    backgroundColor: '#3a1a1a',
    color: '#f85149',
    border: '1px solid #da3633',
  },
  error: {
    backgroundColor: '#2d1117',
    border: '1px solid #da3633',
    borderRadius: '6px',
    padding: '12px 16px',
    color: '#f85149',
    fontSize: '14px',
    marginBottom: '16px',
  },
};

const CustomDot = (props) => {
  const { cx, cy, payload } = props;
  if (!payload.action) return null;
  const isBuy = payload.action === 'BUY';
  return (
    <circle
      cx={cx}
      cy={cy}
      r={5}
      fill={isBuy ? '#3fb950' : '#f85149'}
      stroke={isBuy ? '#2ea043' : '#da3633'}
      strokeWidth={2}
    />
  );
};

export default function App() {
  const [ticker, setTicker] = useState('AAPL');
  const [startDate, setStartDate] = useState('2023-01-01');
  const [endDate, setEndDate] = useState('2024-01-01');
  const [strategy, setStrategy] = useState('');
  const [strategies, setStrategies] = useState([]);
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    axios
      .get(`${API}/strategies`)
      .then((res) => {
        const data = res.data;
        const list = Array.isArray(data) ? data : data.strategies || [];
        setStrategies(list);
        if (list.length > 0) setStrategy(list[0].id || list[0]);
      })
      .catch(() => {
        setStrategies(['SMA Crossover', 'RSI Mean Reversion', 'Momentum']);
        setStrategy('SMA Crossover');
      });
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setResults(null);
    try {
      const res = await axios.post(`${API}/backtest`, {
        ticker,
        start_date: startDate,
        end_date: endDate,
        strategy,
      });
      setResults(res.data);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.message ||
          'Backtest failed. Is the backend running?'
      );
    } finally {
      setLoading(false);
    }
  };

  const totalReturn = results?.total_return ?? results?.totalReturn;
  const numTrades = results?.num_trades ?? results?.numTrades ?? results?.total_trades;
  const winRate = results?.win_rate ?? results?.winRate;
  const maxDrawdown = results?.max_drawdown ?? results?.maxDrawdown;
  const trades = results?.trades ?? [];

  const chartData = trades.map((t) => ({
    date: t.date,
    price: t.price,
    action: t.action,
  }));

  const formatPct = (val) =>
    val !== undefined && val !== null ? `${(+val).toFixed(2)}%` : '—';

  const returnColor =
    totalReturn === undefined || totalReturn === null
      ? styles.neutral
      : +totalReturn >= 0
      ? styles.positive
      : styles.negative;

  return (
    <div style={styles.app}>
      <div style={styles.header}>
        <h1 style={styles.title}>Trading Backtester</h1>
        <p style={styles.subtitle}>Test your strategy against historical market data</p>
      </div>

      {/* Form */}
      <div style={styles.card}>
        <h2 style={styles.cardTitle}>Backtest Parameters</h2>
        <form onSubmit={handleSubmit}>
          <div style={styles.formGrid}>
            <div style={styles.fieldGroup}>
              <label style={styles.label}>Ticker Symbol</label>
              <input
                style={styles.input}
                value={ticker}
                onChange={(e) => setTicker(e.target.value.toUpperCase())}
                placeholder="e.g. AAPL"
                required
              />
            </div>
            <div style={styles.fieldGroup}>
              <label style={styles.label}>Start Date</label>
              <input
                style={styles.input}
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                required
              />
            </div>
            <div style={styles.fieldGroup}>
              <label style={styles.label}>End Date</label>
              <input
                style={styles.input}
                type="date"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                required
              />
            </div>
            <div style={styles.fieldGroup}>
              <label style={styles.label}>Strategy</label>
              <select
                style={styles.select}
                value={strategy}
                onChange={(e) => setStrategy(e.target.value)}
                required
              >
                {strategies.map((s) => {
                  const val = s.id || s;
                  const label = s.name || s;
                  return (
                    <option key={val} value={val}>
                      {label}
                    </option>
                  );
                })}
              </select>
            </div>
          </div>
          <button
            type="submit"
            style={loading ? styles.buttonDisabled : styles.button}
            disabled={loading}
          >
            {loading ? 'Running Backtest...' : 'Run Backtest'}
          </button>
        </form>
      </div>

      {error && <div style={styles.error}>{error}</div>}

      {results && (
        <>
          {/* Metrics */}
          <div style={styles.card}>
            <h2 style={styles.cardTitle}>Performance Summary</h2>
            <div style={styles.metricsGrid}>
              <div style={styles.metricCard}>
                <div style={{ ...styles.metricValue, ...returnColor }}>
                  {formatPct(totalReturn)}
                </div>
                <div style={styles.metricLabel}>Total Return</div>
              </div>
              <div style={styles.metricCard}>
                <div style={{ ...styles.metricValue, ...styles.neutral }}>
                  {numTrades ?? '—'}
                </div>
                <div style={styles.metricLabel}>Total Trades</div>
              </div>
              <div style={styles.metricCard}>
                <div style={{ ...styles.metricValue, ...styles.positive }}>
                  {formatPct(winRate)}
                </div>
                <div style={styles.metricLabel}>Win Rate</div>
              </div>
              <div style={styles.metricCard}>
                <div style={{ ...styles.metricValue, ...styles.negative }}>
                  {formatPct(maxDrawdown)}
                </div>
                <div style={styles.metricLabel}>Max Drawdown</div>
              </div>
            </div>
          </div>

          {/* Chart */}
          {chartData.length > 0 && (
            <div style={styles.card}>
              <h2 style={styles.cardTitle}>Price & Trade Signals</h2>
              <ResponsiveContainer width="100%" height={320}>
                <LineChart data={chartData} margin={{ top: 8, right: 24, left: 0, bottom: 8 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#21262d" />
                  <XAxis
                    dataKey="date"
                    tick={{ fill: '#8b949e', fontSize: 11 }}
                    tickLine={false}
                    axisLine={{ stroke: '#30363d' }}
                  />
                  <YAxis
                    tick={{ fill: '#8b949e', fontSize: 11 }}
                    tickLine={false}
                    axisLine={{ stroke: '#30363d' }}
                    tickFormatter={(v) => `$${v}`}
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#161b22',
                      border: '1px solid #30363d',
                      borderRadius: '6px',
                      color: '#c9d1d9',
                    }}
                    formatter={(val, name) => [`$${(+val).toFixed(2)}`, 'Price']}
                  />
                  <Legend wrapperStyle={{ color: '#8b949e', fontSize: '12px' }} />
                  <Line
                    type="monotone"
                    dataKey="price"
                    stroke="#58a6ff"
                    strokeWidth={2}
                    dot={<CustomDot />}
                    activeDot={{ r: 6, fill: '#58a6ff' }}
                    name="Price"
                  />
                </LineChart>
              </ResponsiveContainer>
              <div style={{ display: 'flex', gap: '20px', marginTop: '12px', fontSize: '12px' }}>
                <span>
                  <span
                    style={{
                      display: 'inline-block',
                      width: 10,
                      height: 10,
                      borderRadius: '50%',
                      backgroundColor: '#3fb950',
                      marginRight: 6,
                    }}
                  />
                  BUY signal
                </span>
                <span>
                  <span
                    style={{
                      display: 'inline-block',
                      width: 10,
                      height: 10,
                      borderRadius: '50%',
                      backgroundColor: '#f85149',
                      marginRight: 6,
                    }}
                  />
                  SELL signal
                </span>
              </div>
            </div>
          )}

          {/* Trade History */}
          {trades.length > 0 && (
            <div style={styles.card}>
              <h2 style={styles.cardTitle}>Trade History</h2>
              <div style={{ overflowX: 'auto' }}>
                <table style={styles.table}>
                  <thead>
                    <tr>
                      <th style={styles.th}>Date</th>
                      <th style={styles.th}>Action</th>
                      <th style={styles.th}>Price</th>
                    </tr>
                  </thead>
                  <tbody>
                    {trades.map((trade, i) => (
                      <tr key={i}>
                        <td style={styles.td}>{trade.date}</td>
                        <td style={styles.td}>
                          <span
                            style={{
                              ...styles.badge,
                              ...(trade.action === 'BUY' ? styles.buyBadge : styles.sellBadge),
                            }}
                          >
                            {trade.action}
                          </span>
                        </td>
                        <td style={styles.td}>${(+trade.price).toFixed(2)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
