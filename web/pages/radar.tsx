import { useState, useEffect } from 'react';
import Head from 'next/head';
import Layout from '@/components/Layout';
import { useToast } from '@/components/Toast';
import { 
  Card, 
  Badge, 
  Button, 
  EmptyState, 
  AlertCardSkeleton,
  ProgressBar 
} from '@/components/ui';
import { 
  Radio,
  AlertTriangle, 
  TrendingUp,
  Lightbulb,
  RefreshCw,
  Filter,
  Zap,
  Users,
  Clock,
  ChevronRight,
  X,
  Target,
  Sparkles,
  Download,
  Mail,
  Settings,
  ChevronDown,
  Copy,
  Check,
  History,
  Trash2,
  RotateCcw,
  HelpCircle
} from 'lucide-react';

interface Alert {
  id: string;
  title: string;
  opportunity_type: string;
  urgency: string;
  category: string;
  pain_point: string;
  signal_count: number;
  keywords: string[];
  sources: string[];
  detected_at: string;
}

interface Suggestion {
  alert_id: string;
  brand: string;
  product_name: string;
  product_type: string;
  key_ingredients: string[];
  price_range: string;
  confidence_score: number;
  // Marketing suggestions
  target_audience?: string;
  marketing_hook?: string;
  content_themes?: string[];
  recommended_channels?: string[];
  influencer_type?: string;
  launch_strategy?: string;
}

interface ScanHistoryItem {
  id: string;
  timestamp: string;
  label: string;
  categories: string[];
  sources: string[];
  alerts_count: number;
  suggestions_count: number;
  scan_depth: string;
}

// Human-readable category names
const categoryLabels: Record<string, string> = {
  mm_hair: 'Hair Care',
  mm_beard: 'Beard Care',
  mm_nutrition: 'Nutrition',
  mm_performance: 'Performance',
  mm_skin: 'Skincare',
  mm_hygiene: 'Hygiene',
  bw_hair: 'Hair Health',
  bw_body: 'Body Care',
  bw_face: 'Face Care',
  bw_sun: 'Sun Protection',
  bw_health: 'Health',
  lj_kids: 'Kids Vitamins',
  rl_ayurveda: 'Ayurveda',
  rl_energy: 'Energy',
};

// Urgency badge configuration with descriptions
const urgencyConfig: Record<string, { 
  variant: 'error' | 'warning' | 'info' | 'success'; 
  label: string;
  description: string;
  signalRange: string;
}> = {
  critical: { 
    variant: 'error', 
    label: 'Critical',
    description: 'Immediate action required. Very high consumer frustration or rapidly growing demand.',
    signalRange: '30+ signals'
  },
  high: { 
    variant: 'warning', 
    label: 'High Priority',
    description: 'Significant opportunity. Strong consumer interest with clear pain points.',
    signalRange: '20-29 signals'
  },
  medium: { 
    variant: 'info', 
    label: 'Medium',
    description: 'Moderate opportunity worth monitoring. Growing consumer discussion.',
    signalRange: '10-19 signals'
  },
  low: { 
    variant: 'success', 
    label: 'Low',
    description: 'Early signal. Could develop into larger trend over time.',
    signalRange: '<10 signals'
  },
};

// Opportunity type configuration with descriptions
const typeConfig: Record<string, { 
  icon: React.ReactNode; 
  label: string; 
  bgColor: string; 
  textColor: string;
  description: string;
}> = {
  pain_point: { 
    icon: <AlertTriangle className="h-4 w-4" />, 
    label: 'Pain Point', 
    bgColor: 'bg-red-100 dark:bg-red-900/30', 
    textColor: 'text-red-600 dark:text-red-400',
    description: 'Consumers expressing frustration or dissatisfaction with existing products/solutions.'
  },
  unmet_need: { 
    icon: <Target className="h-4 w-4" />, 
    label: 'Unmet Need', 
    bgColor: 'bg-yellow-100 dark:bg-yellow-900/30', 
    textColor: 'text-yellow-600 dark:text-yellow-400',
    description: 'Consumers searching for products or features that don\'t currently exist in the market.'
  },
  emerging_trend: { 
    icon: <TrendingUp className="h-4 w-4" />, 
    label: 'Emerging Trend', 
    bgColor: 'bg-green-100 dark:bg-green-900/30', 
    textColor: 'text-green-600 dark:text-green-400',
    description: 'Growing interest in new ingredients, formulations, or product categories.'
  },
};

export default function RadarPage() {
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [suggestions, setSuggestions] = useState<Suggestion[]>([]);
  const [loading, setLoading] = useState(true);
  const [scanning, setScanning] = useState(false);
  const [filter, setFilter] = useState<string>('all');
  const [typeFilter, setTypeFilter] = useState<string>('all');
  const [selectedAlert, setSelectedAlert] = useState<Alert | null>(null);
  const [generatingFor, setGeneratingFor] = useState<string | null>(null);
  const { addToast } = useToast();

  // Scan settings
  const [showScanSettings, setShowScanSettings] = useState(false);
  const [scanDepth, setScanDepth] = useState('standard');
  const [maxSignals, setMaxSignals] = useState(100);
  const [selectedCategories, setSelectedCategories] = useState<string[]>([
    'mm_hair', 'mm_beard', 'bw_hair', 'bw_face', 'lj_kids', 'rl_ayurveda'
  ]);

  // Export state
  const [showEmailModal, setShowEmailModal] = useState(false);
  const [emailAddress, setEmailAddress] = useState('');
  const [exporting, setExporting] = useState(false);
  const [copied, setCopied] = useState(false);

  // Data sources
  const [selectedSources, setSelectedSources] = useState<string[]>(['reddit', 'google_trends']);
  const availableSources = [
    { id: 'reddit', label: 'Reddit', description: 'r/SkincareAddiction, r/Supplements, r/IndianSkincareAddicts' },
    { id: 'youtube', label: 'YouTube', description: 'Product review video comments' },
    { id: 'quora', label: 'Quora', description: 'Health and wellness Q&A' },
    { id: 'healthforums', label: 'Health Forums', description: 'HealthUnlocked, Patient.info' },
    { id: 'trustpilot', label: 'Trustpilot', description: 'Brand and product reviews' },
    { id: 'mouthshut', label: 'MouthShut', description: 'Indian consumer reviews' },
    { id: 'google_trends', label: 'Google Trends', description: 'Search interest data' },
    { id: 'news', label: 'Health News', description: 'Publications and blogs' },
    { id: 'tiktok', label: 'TikTok', description: 'Short-form video trends', coming_soon: true },
    { id: 'linkedin', label: 'LinkedIn', description: 'Industry discussions', coming_soon: true },
  ];

  // Scan history
  const [scanHistory, setScanHistory] = useState<ScanHistoryItem[]>([]);
  const [showHistoryPanel, setShowHistoryPanel] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [currentScanLabel, setCurrentScanLabel] = useState<string | null>(null);
  const [showLegend, setShowLegend] = useState(false);

  // Scheduled scans
  interface ScheduledScan {
    id: string;
    name: string;
    schedule_type: string;
    schedule_time: string;
    schedule_days?: string[];
    categories: string[];
    sources: string[];
    enabled: boolean;
  }
  const [scheduledScans, setScheduledScans] = useState<ScheduledScan[]>([]);
  const [showScheduleModal, setShowScheduleModal] = useState(false);
  const [newScheduleName, setNewScheduleName] = useState('');
  const [newScheduleType, setNewScheduleType] = useState('daily');
  const [newScheduleTime, setNewScheduleTime] = useState('09:00');
  const [newScheduleDays, setNewScheduleDays] = useState<string[]>(['monday', 'wednesday', 'friday']);

  useEffect(() => {
    fetchData();
    fetchSchedules();
    fetchScanHistory();
    // Auto-refresh every 30 seconds
    const interval = setInterval(fetchData, 30000);
    return () => clearInterval(interval);
  }, [filter]);

  const fetchData = async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams({ limit: '50' });
      if (filter !== 'all') params.append('urgency', filter);
      
      const alertRes = await fetch(`/api/radar/alerts?${params}`);
      if (alertRes.ok) setAlerts(await alertRes.json());

      const sugRes = await fetch('/api/radar/suggestions?limit=20');
      if (sugRes.ok) setSuggestions(await sugRes.json());
    } catch (error) {
      console.error('Failed to fetch:', error);
      addToast({ type: 'error', title: 'Error', message: 'Failed to load opportunities' });
    }
    setLoading(false);
  };

  const fetchScanHistory = async () => {
    try {
      const res = await fetch('/api/radar/history?limit=20');
      if (res.ok) {
        const data = await res.json();
        setScanHistory(data);
      }
    } catch (error) {
      console.error('Failed to fetch scan history:', error);
    }
  };

  const loadScanFromHistory = async (scanId: string) => {
    setLoadingHistory(true);
    try {
      const res = await fetch(`/api/radar/history/${scanId}/load`, { method: 'POST' });
      if (res.ok) {
        const data = await res.json();
        setCurrentScanLabel(data.label);
        await fetchData();
        setShowHistoryPanel(false);
        addToast({ 
          type: 'success', 
          title: 'Scan Loaded', 
          message: `Loaded "${data.label}" with ${data.alerts_count} alerts` 
        });
      } else {
        addToast({ type: 'error', title: 'Error', message: 'Failed to load scan' });
      }
    } catch (error) {
      console.error('Failed to load scan:', error);
      addToast({ type: 'error', title: 'Error', message: 'Failed to load scan' });
    }
    setLoadingHistory(false);
  };

  const deleteScanFromHistory = async (scanId: string) => {
    try {
      const res = await fetch(`/api/radar/history/${scanId}`, { method: 'DELETE' });
      if (res.ok) {
        setScanHistory(prev => prev.filter(s => s.id !== scanId));
        addToast({ type: 'success', title: 'Deleted', message: 'Scan removed from history' });
      }
    } catch (error) {
      console.error('Failed to delete scan:', error);
    }
  };

  const fetchSchedules = async () => {
    try {
      const res = await fetch('/api/scan/schedules');
      if (res.ok) {
        const data = await res.json();
        setScheduledScans(data.schedules || []);
      }
    } catch (error) {
      console.error('Failed to fetch schedules:', error);
    }
  };

  const createSchedule = async () => {
    if (!newScheduleName.trim()) {
      addToast({ type: 'error', title: 'Error', message: 'Please enter a schedule name' });
      return;
    }
    
    try {
      const res = await fetch('/api/scan/schedules', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: newScheduleName,
          categories: selectedCategories,
          sources: selectedSources,
          scan_depth: scanDepth,
          max_signals: maxSignals,
          schedule_type: newScheduleType,
          schedule_time: newScheduleTime,
          schedule_days: newScheduleDays,
          enabled: true,
        }),
      });
      
      if (res.ok) {
        addToast({ type: 'success', title: 'Created', message: `Schedule "${newScheduleName}" created` });
        setShowScheduleModal(false);
        setNewScheduleName('');
        fetchSchedules();
      } else {
        const err = await res.json();
        addToast({ type: 'error', title: 'Error', message: err.detail || 'Failed to create schedule' });
      }
    } catch (error) {
      addToast({ type: 'error', title: 'Error', message: 'Failed to create schedule' });
    }
  };

  const toggleSchedule = async (scheduleId: string) => {
    try {
      const res = await fetch(`/api/scan/schedules/${scheduleId}/toggle`, { method: 'POST' });
      if (res.ok) {
        fetchSchedules();
      }
    } catch (error) {
      addToast({ type: 'error', title: 'Error', message: 'Failed to toggle schedule' });
    }
  };

  const runScheduleNow = async (scheduleId: string) => {
    try {
      const res = await fetch(`/api/scan/schedules/${scheduleId}/run`, { method: 'POST' });
      if (res.ok) {
        const data = await res.json();
        addToast({ type: 'success', title: 'Scan Triggered', message: data.message });
        fetchSchedules();
        setTimeout(fetchData, 2000);
      }
    } catch (error) {
      addToast({ type: 'error', title: 'Error', message: 'Failed to trigger scan' });
    }
  };

  const deleteSchedule = async (scheduleId: string) => {
    try {
      const res = await fetch(`/api/scan/schedules/${scheduleId}`, { method: 'DELETE' });
      if (res.ok) {
        addToast({ type: 'success', title: 'Deleted', message: 'Schedule removed' });
        fetchSchedules();
      }
    } catch (error) {
      addToast({ type: 'error', title: 'Error', message: 'Failed to delete schedule' });
    }
  };

  const startScan = async () => {
    setScanning(true);
    const depthLabels: Record<string, string> = {
      quick: 'Quick scan (24 hours)',
      standard: 'Standard scan (7 days)',
      deep: 'Deep scan (30 days)',
      comprehensive: 'Comprehensive scan (90 days)',
    };
    addToast({ 
      type: 'info', 
      title: 'Scan Started', 
      message: `${depthLabels[scanDepth]} — Scanning ${selectedSources.length} sources across ${selectedCategories.length} categories...` 
    });
    try {
      const response = await fetch('/api/radar/scan', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          categories: selectedCategories,
          max_signals: maxSignals,
          scan_depth: scanDepth,
          include_sources: selectedSources,
        }),
      });
      const result = await response.json();
      
      // Shorter visual delay then fetch fresh data
      const scanDuration = scanDepth === 'quick' ? 1000 : scanDepth === 'deep' ? 2500 : 1500;
      setTimeout(async () => {
        await fetchData();
        await fetchScanHistory(); // Refresh history after scan
        setCurrentScanLabel(result.scan_label || null);
        addToast({ 
          type: 'success', 
          title: 'Scan Complete', 
          message: `Found ${result.alerts_found || 0} opportunities with ${result.suggestions_generated || 0} suggestions!` 
        });
        setScanning(false);
        setShowScanSettings(false);
      }, scanDuration);
    } catch (error) {
      addToast({ type: 'error', title: 'Scan Failed', message: 'Please try again later.' });
      setScanning(false);
    }
  };

  const generateSuggestion = async (alertId: string) => {
    setGeneratingFor(alertId);
    addToast({ type: 'info', title: 'Generating', message: 'AI is crafting a product suggestion...' });
    try {
      await fetch(`/api/radar/suggestions/${alertId}/generate`, { method: 'POST' });
      setTimeout(async () => {
        await fetchData();
        addToast({ type: 'success', title: 'Suggestion Ready', message: 'Product concept generated!' });
        setGeneratingFor(null);
      }, 2000);
    } catch (error) {
      addToast({ type: 'error', title: 'Error', message: 'Failed to generate suggestion.' });
      setGeneratingFor(null);
    }
  };

  const getSuggestionForAlert = (alertId: string) => 
    suggestions.find(s => s.alert_id === alertId);

  // Export functions
  const downloadOpportunity = async (alertId: string, format: 'json' | 'csv' = 'json') => {
    setExporting(true);
    try {
      const res = await fetch('/api/export/opportunities', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ alert_ids: [alertId], format, include_suggestions: true }),
      });
      const data = await res.json();
      
      let content: string;
      let mimeType: string;
      let filename: string;
      
      if (format === 'csv') {
        content = data.content;
        mimeType = 'text/csv';
        filename = data.filename;
      } else {
        content = JSON.stringify(data.data, null, 2);
        mimeType = 'application/json';
        filename = `prism_opportunity_${alertId}.json`;
      }
      
      const blob = new Blob([content], { type: mimeType });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
      
      addToast({ type: 'success', title: 'Downloaded', message: `Opportunity exported as ${format.toUpperCase()}` });
    } catch (error) {
      addToast({ type: 'error', title: 'Download Failed', message: 'Could not export opportunity' });
    }
    setExporting(false);
  };

  const copyToClipboard = async (alertId: string) => {
    const alert = alerts.find(a => a.id === alertId);
    const suggestion = getSuggestionForAlert(alertId);
    if (!alert) return;
    
    const text = [
      `OPPORTUNITY: ${alert.title}`,
      `Type: ${alert.opportunity_type.replace('_', ' ')}`,
      `Urgency: ${alert.urgency}`,
      `Category: ${categoryLabels[alert.category] || alert.category}`,
      `Signals: ${alert.signal_count}`,
      '',
      `Pain Point: ${alert.pain_point}`,
      `Keywords: ${alert.keywords.join(', ')}`,
    ];
    
    if (suggestion) {
      text.push(
        '',
        '--- AI SUGGESTION ---',
        `Product: ${suggestion.product_name}`,
        `Brand: ${suggestion.brand}`,
        `Type: ${suggestion.product_type}`,
        `Ingredients: ${suggestion.key_ingredients.join(', ')}`,
        `Price: ${suggestion.price_range}`,
        `Confidence: ${Math.round(suggestion.confidence_score * 100)}%`
      );
    }
    
    await navigator.clipboard.writeText(text.join('\n'));
    setCopied(true);
    addToast({ type: 'success', title: 'Copied', message: 'Opportunity copied to clipboard' });
    setTimeout(() => setCopied(false), 2000);
  };

  const sendEmail = async () => {
    if (!selectedAlert || !emailAddress) return;
    
    try {
      const res = await fetch('/api/export/email', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          alert_ids: [selectedAlert.id],
          recipient_email: emailAddress,
          subject: `Project Prism: ${selectedAlert.title}`,
        }),
      });
      const data = await res.json();
      
      // Open mailto link
      window.location.href = data.mailto_url;
      
      setShowEmailModal(false);
      setEmailAddress('');
      addToast({ type: 'success', title: 'Email Ready', message: 'Opening your email client...' });
    } catch (error) {
      addToast({ type: 'error', title: 'Error', message: 'Could not prepare email' });
    }
  };

  // Apply filters
  const filteredAlerts = alerts.filter(alert => {
    if (typeFilter !== 'all' && alert.opportunity_type !== typeFilter) return false;
    return true;
  });

  // Stats
  const criticalCount = alerts.filter(a => a.urgency === 'critical').length;
  const highCount = alerts.filter(a => a.urgency === 'high').length;
  const withSuggestions = alerts.filter(a => getSuggestionForAlert(a.id)).length;

  return (
    <Layout>
      <Head>
        <title>Opportunity Radar | Project Prism</title>
      </Head>

      {/* Page Header */}
      <div className="mb-8">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-gray-900 dark:text-white flex items-center gap-3">
              <div className="p-2 bg-orange-100 dark:bg-orange-900/30 rounded-lg">
                <Radio className="h-6 w-6 text-orange-600 dark:text-orange-400" />
              </div>
              Opportunity Radar
            </h1>
            <p className="text-gray-500 dark:text-gray-400 mt-1">Real-time consumer signal detection</p>
          </div>
          <div className="flex items-center gap-2" data-tour="scan-controls">
            <button
              onClick={() => setShowHistoryPanel(!showHistoryPanel)}
              className={`p-2 rounded-lg border transition-colors relative ${
                showHistoryPanel 
                  ? 'bg-purple-50 dark:bg-purple-900/30 border-purple-200 dark:border-purple-700 text-purple-600 dark:text-purple-400' 
                  : 'border-gray-200 dark:border-slate-600 text-gray-500 dark:text-gray-400 hover:bg-gray-50 dark:hover:bg-slate-700'
              }`}
              title="Scan History"
            >
              <History className="h-5 w-5" />
              {scanHistory.length > 0 && (
                <span className="absolute -top-1 -right-1 bg-purple-500 text-white text-[10px] font-bold rounded-full h-4 w-4 flex items-center justify-center">
                  {scanHistory.length}
                </span>
              )}
            </button>
            <button
              onClick={() => setShowScanSettings(!showScanSettings)}
              className={`p-2 rounded-lg border transition-colors ${
                showScanSettings 
                  ? 'bg-blue-50 dark:bg-blue-900/30 border-blue-200 dark:border-blue-700 text-blue-600 dark:text-blue-400' 
                  : 'border-gray-200 dark:border-slate-600 text-gray-500 dark:text-gray-400 hover:bg-gray-50 dark:hover:bg-slate-700'
              }`}
              title="Scan Settings"
              data-tour="scan-settings"
            >
              <Settings className="h-5 w-5" />
            </button>
            <span data-tour="scan-button">
              <Button onClick={startScan} loading={scanning} icon={RefreshCw}>
                {scanning ? 'Scanning...' : 'Run Scan'}
              </Button>
            </span>
          </div>
        </div>
      </div>

      {/* Scan Settings Panel */}
      {showScanSettings && (
        <Card className="mb-6 border-blue-200 dark:border-blue-800 bg-blue-50/50 dark:bg-blue-900/20">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-semibold text-gray-900 dark:text-white flex items-center gap-2">
              <Settings className="h-4 w-4" />
              Scan Configuration
            </h3>
            <button
              onClick={() => setShowScanSettings(false)}
              className="text-gray-400 hover:text-gray-600 dark:hover:text-gray-300"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
          
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {/* Scan Depth */}
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                Scan Depth
              </label>
              <select
                value={scanDepth}
                onChange={(e) => setScanDepth(e.target.value)}
                className="w-full border border-gray-300 dark:border-slate-600 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500 focus:border-blue-500 bg-white dark:bg-slate-700 dark:text-white"
              >
                <option value="quick">Quick (24 hours)</option>
                <option value="standard">Standard (7 days)</option>
                <option value="deep">Deep (30 days)</option>
                <option value="comprehensive">Comprehensive (90 days)</option>
              </select>
              <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">
                Deeper scans find more opportunities but take longer
              </p>
            </div>

            {/* Max Signals */}
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                Max Signals: {maxSignals}
              </label>
              <input
                type="range"
                min="50"
                max="500"
                step="50"
                value={maxSignals}
                onChange={(e) => setMaxSignals(Number(e.target.value))}
                className="w-full h-2 bg-gray-200 dark:bg-slate-600 rounded-lg appearance-none cursor-pointer accent-blue-600"
              />
              <div className="flex justify-between text-xs text-gray-500 dark:text-gray-400 mt-1">
                <span>50</span>
                <span>250</span>
                <span>500</span>
              </div>
            </div>

            {/* Categories */}
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                Categories ({selectedCategories.length} selected)
              </label>
              <div className="flex flex-wrap gap-1.5 max-h-24 overflow-y-auto">
                {Object.entries(categoryLabels).map(([id, name]) => (
                  <button
                    key={id}
                    onClick={() => {
                      setSelectedCategories(prev =>
                        prev.includes(id)
                          ? prev.filter(c => c !== id)
                          : [...prev, id]
                      );
                    }}
                    className={`px-2 py-1 text-xs rounded-lg transition-colors ${
                      selectedCategories.includes(id)
                        ? 'bg-blue-600 text-white'
                        : 'bg-gray-100 dark:bg-slate-600 text-gray-600 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-slate-500'
                    }`}
                  >
                    {name}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* Data Sources Section */}
          <div className="mt-6 pt-6 border-t border-blue-200 dark:border-blue-800">
            <h4 className="font-medium text-gray-900 dark:text-white mb-3 flex items-center gap-2">
              <Radio className="h-4 w-4" />
              Data Sources ({selectedSources.length} selected)
            </h4>
            <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-2">
              {availableSources.map((source) => (
                <button
                  key={source.id}
                  onClick={() => {
                    if (!source.coming_soon) {
                      setSelectedSources(prev =>
                        prev.includes(source.id)
                          ? prev.filter(s => s !== source.id)
                          : [...prev, source.id]
                      );
                    }
                  }}
                  disabled={source.coming_soon}
                  className={`p-3 rounded-lg text-left transition-all ${
                    source.coming_soon
                      ? 'bg-gray-50 dark:bg-slate-700 text-gray-400 dark:text-gray-500 cursor-not-allowed'
                      : selectedSources.includes(source.id)
                        ? 'bg-green-100 dark:bg-green-900/40 border-2 border-green-500 text-green-800 dark:text-green-300'
                        : 'bg-white dark:bg-slate-700 border border-gray-200 dark:border-slate-600 hover:border-gray-300 dark:hover:border-slate-500 text-gray-700 dark:text-gray-300'
                  }`}
                  title={source.description}
                >
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-medium">{source.label}</span>
                    {source.coming_soon && (
                      <span className="text-xs bg-gray-200 dark:bg-slate-600 text-gray-500 dark:text-gray-400 px-1.5 py-0.5 rounded">Soon</span>
                    )}
                  </div>
                </button>
              ))}
            </div>
          </div>

          {/* Scheduled Scans Section */}
          <div className="mt-6 pt-6 border-t border-blue-200 dark:border-blue-800">
            <div className="flex items-center justify-between mb-3">
              <h4 className="font-medium text-gray-900 dark:text-white flex items-center gap-2">
                <Clock className="h-4 w-4" />
                Scheduled Scans
              </h4>
              <button
                onClick={() => setShowScheduleModal(true)}
                className="text-sm text-blue-600 dark:text-blue-400 hover:text-blue-700 dark:hover:text-blue-300 font-medium flex items-center gap-1"
              >
                + Add Schedule
              </button>
            </div>
            
            {scheduledScans.length === 0 ? (
              <p className="text-sm text-gray-500 dark:text-gray-400 py-4 text-center bg-white dark:bg-slate-700 rounded-lg border border-dashed border-gray-300 dark:border-slate-600">
                No scheduled scans. Create one to automate opportunity detection.
              </p>
            ) : (
              <div className="space-y-2">
                {scheduledScans.map((schedule) => (
                  <div
                    key={schedule.id}
                    className={`flex items-center justify-between p-3 bg-white dark:bg-slate-700 rounded-lg border ${
                      schedule.enabled ? 'border-green-200 dark:border-green-700' : 'border-gray-200 dark:border-slate-600'
                    }`}
                  >
                    <div className="flex items-center gap-3">
                      <button
                        onClick={() => toggleSchedule(schedule.id)}
                        className={`w-10 h-6 rounded-full transition-colors ${
                          schedule.enabled ? 'bg-green-500' : 'bg-gray-300 dark:bg-slate-500'
                        } relative`}
                      >
                        <span
                          className={`absolute top-1 w-4 h-4 rounded-full bg-white transition-transform ${
                            schedule.enabled ? 'left-5' : 'left-1'
                          }`}
                        />
                      </button>
                      <div>
                        <p className="font-medium text-gray-900 dark:text-white">{schedule.name}</p>
                        <p className="text-xs text-gray-500 dark:text-gray-400">
                          {schedule.schedule_type === 'daily' && `Daily at ${schedule.schedule_time}`}
                          {schedule.schedule_type === 'weekly' && `${schedule.schedule_days?.join(', ')} at ${schedule.schedule_time}`}
                          {schedule.schedule_type === 'hourly' && `Every hour at :${schedule.schedule_time?.split(':')[1] || '00'}`}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="text-xs text-gray-400 dark:text-gray-500">
                        {schedule.sources?.length || 0} sources, {schedule.categories?.length || 0} categories
                      </span>
                      <button
                        onClick={() => runScheduleNow(schedule.id)}
                        className="p-1.5 text-blue-600 dark:text-blue-400 hover:bg-blue-50 dark:hover:bg-blue-900/30 rounded-lg"
                        title="Run Now"
                      >
                        <RefreshCw className="h-4 w-4" />
                      </button>
                      <button
                        onClick={() => deleteSchedule(schedule.id)}
                        className="p-1.5 text-red-500 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-900/30 rounded-lg"
                        title="Delete"
                      >
                        <X className="h-4 w-4" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </Card>
      )}

      {/* Scan History Panel */}
      {showHistoryPanel && (
        <Card className="mb-6 border-purple-200 dark:border-purple-800 bg-purple-50/50 dark:bg-purple-900/20">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-semibold text-gray-900 dark:text-white flex items-center gap-2">
              <History className="h-4 w-4" />
              Scan History
              {currentScanLabel && (
                <span className="text-sm font-normal text-purple-600 dark:text-purple-400 ml-2">
                  Currently viewing: {currentScanLabel}
                </span>
              )}
            </h3>
            <button
              onClick={() => setShowHistoryPanel(false)}
              className="text-gray-400 hover:text-gray-600 dark:hover:text-gray-300"
            >
              <X className="h-4 w-4" />
            </button>
          </div>

          {scanHistory.length === 0 ? (
            <div className="text-center py-8">
              <History className="h-10 w-10 text-gray-300 dark:text-gray-600 mx-auto mb-3" />
              <p className="text-gray-500 dark:text-gray-400">No scan history yet</p>
              <p className="text-sm text-gray-400 dark:text-gray-500">Run a scan to save it to history</p>
            </div>
          ) : (
            <div className="space-y-2 max-h-80 overflow-y-auto">
              {scanHistory.map((scan) => (
                <div
                  key={scan.id}
                  className="flex items-center justify-between p-3 bg-white dark:bg-slate-800 rounded-lg border border-gray-200 dark:border-slate-700 hover:border-purple-300 dark:hover:border-purple-700 transition-colors"
                >
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <Clock className="h-4 w-4 text-gray-400 dark:text-gray-500 flex-shrink-0" />
                      <span className="font-medium text-gray-900 dark:text-white truncate">{scan.label}</span>
                    </div>
                    <div className="flex items-center gap-3 mt-1 text-xs text-gray-500 dark:text-gray-400">
                      <span>{scan.alerts_count} alerts</span>
                      <span>•</span>
                      <span>{scan.suggestions_count} suggestions</span>
                      <span>•</span>
                      <span className="capitalize">{scan.scan_depth}</span>
                    </div>
                  </div>
                  <div className="flex items-center gap-1 ml-3">
                    <button
                      onClick={() => loadScanFromHistory(scan.id)}
                      disabled={loadingHistory}
                      className="p-2 text-purple-600 dark:text-purple-400 hover:bg-purple-100 dark:hover:bg-purple-900/50 rounded-lg transition-colors disabled:opacity-50"
                      title="Load this scan"
                    >
                      <RotateCcw className="h-4 w-4" />
                    </button>
                    <button
                      onClick={() => deleteScanFromHistory(scan.id)}
                      className="p-2 text-red-500 hover:bg-red-50 dark:hover:bg-red-900/30 rounded-lg transition-colors"
                      title="Delete from history"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}

          <div className="mt-4 pt-3 border-t border-purple-200 dark:border-purple-800">
            <p className="text-xs text-gray-500 dark:text-gray-400">
              Last {scanHistory.length} scans are saved. Load a previous scan to review its results.
            </p>
          </div>
        </Card>
      )}

      {/* Status & Stats Bar */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-6">
        <Card padding="sm" className="text-center">
          <p className="text-2xl font-bold text-gray-900 dark:text-white">{alerts.length}</p>
          <p className="text-xs text-gray-500 dark:text-gray-400">Total Opportunities</p>
        </Card>
        <Card padding="sm" className="text-center border-l-4 border-l-red-500">
          <p className="text-2xl font-bold text-red-600 dark:text-red-400">{criticalCount}</p>
          <p className="text-xs text-gray-500 dark:text-gray-400">Critical</p>
        </Card>
        <Card padding="sm" className="text-center border-l-4 border-l-orange-500">
          <p className="text-2xl font-bold text-orange-600 dark:text-orange-400">{highCount}</p>
          <p className="text-xs text-gray-500 dark:text-gray-400">High Priority</p>
        </Card>
        <Card padding="sm" className="text-center border-l-4 border-l-green-500">
          <p className="text-2xl font-bold text-green-600 dark:text-green-400">{withSuggestions}</p>
          <p className="text-xs text-gray-500 dark:text-gray-400">With Suggestions</p>
        </Card>
      </div>

      {/* Filters Bar */}
      <Card className="mb-6" padding="sm" data-tour="filters">
        <div className="flex flex-wrap items-center gap-4">
          <div className="flex items-center gap-2">
            <div className={`h-2.5 w-2.5 rounded-full ${scanning ? 'bg-green-500 animate-pulse' : 'bg-gray-300 dark:bg-gray-600'}`} />
            <span className="text-sm text-gray-600 dark:text-gray-400">
              {scanning ? 'Scanning forums...' : 'Idle'}
            </span>
          </div>
          
          <div className="h-6 w-px bg-gray-200 dark:bg-slate-600 hidden sm:block" />
          
          <div className="flex items-center gap-2">
            <Filter className="h-4 w-4 text-gray-400 dark:text-gray-500" />
            <select
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
              className="text-sm border border-gray-300 dark:border-slate-600 rounded-lg px-3 py-1.5 focus:ring-2 focus:ring-blue-500 focus:border-blue-500 bg-white dark:bg-slate-700 dark:text-white"
            >
              <option value="all">All Urgencies</option>
              <option value="critical">Critical</option>
              <option value="high">High</option>
              <option value="medium">Medium</option>
              <option value="low">Low</option>
            </select>
          </div>
          
          <div className="flex items-center gap-2">
            <select
              value={typeFilter}
              onChange={(e) => setTypeFilter(e.target.value)}
              className="text-sm border border-gray-300 dark:border-slate-600 rounded-lg px-3 py-1.5 focus:ring-2 focus:ring-blue-500 focus:border-blue-500 bg-white dark:bg-slate-700 dark:text-white"
            >
              <option value="all">All Types</option>
              <option value="pain_point">Pain Points</option>
              <option value="emerging_trend">Emerging Trends</option>
              <option value="unmet_need">Unmet Needs</option>
            </select>
          </div>

          {(filter !== 'all' || typeFilter !== 'all') && (
            <button 
              onClick={() => { setFilter('all'); setTypeFilter('all'); }} 
              className="text-sm text-blue-600 dark:text-blue-400 hover:text-blue-700 dark:hover:text-blue-300 flex items-center gap-1"
            >
              <X className="h-3 w-3" /> Clear filters
            </button>
          )}

          <div className="flex items-center gap-3 ml-auto">
            <button
              onClick={() => setShowLegend(!showLegend)}
              className={`flex items-center gap-1 text-sm transition-colors ${
                showLegend 
                  ? 'text-blue-600 dark:text-blue-400' 
                  : 'text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-300'
              }`}
              title="Show legend"
            >
              <HelpCircle className="h-4 w-4" />
              Legend
            </button>
            <span className="text-sm text-gray-500 dark:text-gray-400">
              Showing {filteredAlerts.length} of {alerts.length}
            </span>
          </div>
        </div>
      </Card>

      {/* Legend Panel */}
      {showLegend && (
        <Card className="mb-6 border-indigo-200 dark:border-indigo-800 bg-indigo-50/50 dark:bg-indigo-900/20">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-semibold text-gray-900 dark:text-white flex items-center gap-2">
              <HelpCircle className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
              Understanding Opportunity Cards
            </h3>
            <button
              onClick={() => setShowLegend(false)}
              className="text-gray-400 hover:text-gray-600 dark:hover:text-gray-300"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
          
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Priority Levels */}
            <div>
              <h4 className="font-medium text-gray-900 dark:text-white mb-3 text-sm uppercase tracking-wide">Priority Levels</h4>
              <p className="text-xs text-gray-500 dark:text-gray-400 mb-3">
                Based on signal count and consumer sentiment intensity
              </p>
              <div className="space-y-3">
                {Object.entries(urgencyConfig).map(([key, config]) => (
                  <div key={key} className="flex items-start gap-3">
                    <Badge variant={config.variant} className="flex-shrink-0 mt-0.5">
                      {config.label}
                    </Badge>
                    <div>
                      <p className="text-sm text-gray-700 dark:text-gray-300">{config.description}</p>
                      <p className="text-xs text-gray-500 dark:text-gray-400 mt-0.5">{config.signalRange}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Opportunity Types */}
            <div>
              <h4 className="font-medium text-gray-900 dark:text-white mb-3 text-sm uppercase tracking-wide">Opportunity Types</h4>
              <p className="text-xs text-gray-500 dark:text-gray-400 mb-3">
                The icon on each card indicates the type of opportunity detected
              </p>
              <div className="space-y-3">
                {Object.entries(typeConfig).map(([key, config]) => (
                  <div key={key} className="flex items-start gap-3">
                    <div className={`p-2 rounded-lg ${config.bgColor} dark:bg-opacity-30 ${config.textColor} flex-shrink-0`}>
                      {config.icon}
                    </div>
                    <div>
                      <p className="font-medium text-sm text-gray-900 dark:text-white">{config.label}</p>
                      <p className="text-sm text-gray-600 dark:text-gray-400">{config.description}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="mt-4 pt-4 border-t border-indigo-200 dark:border-indigo-800">
            <p className="text-xs text-gray-500 dark:text-gray-400">
              <strong>Tip:</strong> Click on any opportunity card to view full details, generate AI product suggestions, and export the data.
            </p>
          </div>
        </Card>
      )}

      {/* Main Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Alerts List */}
        <div className="lg:col-span-2 space-y-4" data-tour="alerts-list">
          {loading ? (
            <div className="space-y-4">
              {[1, 2, 3, 4].map((i) => <AlertCardSkeleton key={i} />)}
            </div>
          ) : filteredAlerts.length === 0 ? (
            <Card>
              <EmptyState
                icon={Radio}
                title="No opportunities detected"
                description={filter !== 'all' || typeFilter !== 'all' 
                  ? "Try adjusting your filters to see more results."
                  : "Run an opportunity scan to detect consumer signals from forums and social media."
                }
                action={{ label: 'Start Scanning', onClick: startScan, loading: scanning }}
              />
            </Card>
          ) : (
            filteredAlerts.map((alert) => {
              const urgency = urgencyConfig[alert.urgency] || urgencyConfig.medium;
              const type = typeConfig[alert.opportunity_type] || typeConfig.pain_point;
              const suggestion = getSuggestionForAlert(alert.id);
              const isSelected = selectedAlert?.id === alert.id;
              const isGenerating = generatingFor === alert.id;
              
              return (
                <Card
                  key={alert.id}
                  hover
                  className={`cursor-pointer transition-all ${
                    isSelected ? 'ring-2 ring-blue-500 shadow-lg' : ''
                  }`}
                  onClick={() => setSelectedAlert(alert)}
                >
                  <div className="flex items-start gap-4">
                    <div className={`p-2 rounded-lg ${type.bgColor} ${type.textColor} flex-shrink-0`}>
                      {type.icon}
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="flex flex-wrap justify-between items-start gap-2 mb-2">
                        <div>
                          <h3 className="font-semibold text-gray-900 dark:text-white group-hover:text-blue-600 dark:group-hover:text-blue-400">
                            {alert.title}
                          </h3>
                          <p className="text-sm text-gray-500 dark:text-gray-400">
                            {categoryLabels[alert.category] || alert.category} • {type.label}
                          </p>
                        </div>
                        <Badge 
                          variant={urgency.variant} 
                          pulse={alert.urgency === 'critical'}
                        >
                          {urgency.label}
                        </Badge>
                      </div>
                      
                      <p className="text-sm text-gray-600 dark:text-gray-300 mb-3 line-clamp-2">
                        {alert.pain_point}
                      </p>
                      
                      <div className="flex flex-wrap gap-1.5 mb-3">
                        {alert.keywords.slice(0, 4).map((kw) => (
                          <span 
                            key={kw} 
                            className="px-2 py-0.5 bg-gray-100 dark:bg-slate-600 text-gray-600 dark:text-gray-300 text-xs rounded-lg"
                          >
                            {kw}
                          </span>
                        ))}
                        {alert.keywords.length > 4 && (
                          <span className="text-xs text-gray-400 dark:text-gray-500">
                            +{alert.keywords.length - 4}
                          </span>
                        )}
                      </div>
                      
                      <div className="flex flex-wrap items-center justify-between gap-2 pt-3 border-t border-gray-100 dark:border-slate-700">
                        <div className="flex items-center gap-3 text-xs text-gray-500 dark:text-gray-400">
                          <span className="flex items-center gap-1">
                            <Users className="h-3 w-3" />
                            {alert.signal_count} signals
                          </span>
                          <span className="flex items-center gap-1">
                            <Clock className="h-3 w-3" />
                            Just now
                          </span>
                          <div className="flex gap-1">
                            {alert.sources.map((s) => (
                              <span 
                                key={s} 
                                className="px-1.5 py-0.5 bg-gray-200 dark:bg-slate-600 rounded text-xs capitalize dark:text-gray-300"
                              >
                                {s}
                              </span>
                            ))}
                          </div>
                        </div>
                        
                        {suggestion ? (
                          <span className="text-green-600 dark:text-green-400 text-sm font-medium flex items-center gap-1">
                            <Zap className="h-3 w-3" />
                            Suggestion ready
                          </span>
                        ) : (
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              generateSuggestion(alert.id);
                            }}
                            disabled={isGenerating}
                            className="text-blue-600 dark:text-blue-400 text-sm font-medium hover:text-blue-700 dark:hover:text-blue-300 flex items-center gap-1 disabled:opacity-50"
                          >
                            {isGenerating ? (
                              <>
                                <RefreshCw className="h-3 w-3 animate-spin" />
                                Generating...
                              </>
                            ) : (
                              <>
                                Generate Suggestion
                                <ChevronRight className="h-3 w-3" />
                              </>
                            )}
                          </button>
                        )}
                      </div>
                    </div>
                  </div>
                </Card>
              );
            })
          )}
        </div>

        {/* Detail Panel */}
        <div className="lg:col-span-1">
          <div className="sticky top-24">
            {selectedAlert ? (
              <Card>
                <div className="flex items-center justify-between mb-4">
                  <h3 className="font-semibold text-lg text-gray-900 dark:text-white">Alert Details</h3>
                  <button 
                    onClick={() => setSelectedAlert(null)}
                    className="text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 lg:hidden"
                  >
                    <X className="h-5 w-5" />
                  </button>
                </div>
                
                <div className="space-y-5">
                  <div>
                    <h4 className="font-semibold text-gray-900 dark:text-white mb-1">{selectedAlert.title}</h4>
                    <Badge 
                      variant={urgencyConfig[selectedAlert.urgency]?.variant || 'info'}
                    >
                      {urgencyConfig[selectedAlert.urgency]?.label || selectedAlert.urgency}
                    </Badge>
                  </div>

                  <div>
                    <label className="text-xs text-gray-500 dark:text-gray-400 uppercase font-medium">Pain Point</label>
                    <p className="text-sm text-gray-700 dark:text-gray-300 mt-1">{selectedAlert.pain_point}</p>
                  </div>
                  
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <label className="text-xs text-gray-500 dark:text-gray-400 uppercase font-medium">Category</label>
                      <p className="text-sm text-gray-700 dark:text-gray-300 mt-1">
                        {categoryLabels[selectedAlert.category] || selectedAlert.category}
                      </p>
                    </div>
                    <div>
                      <label className="text-xs text-gray-500 dark:text-gray-400 uppercase font-medium">Signals</label>
                      <p className="text-2xl font-bold text-gray-900 dark:text-white">{selectedAlert.signal_count}</p>
                    </div>
                  </div>
                  
                  <div>
                    <label className="text-xs text-gray-500 dark:text-gray-400 uppercase font-medium mb-2 block">Keywords</label>
                    <div className="flex flex-wrap gap-1.5">
                      {selectedAlert.keywords.map((kw) => (
                        <span 
                          key={kw} 
                          className="px-2 py-1 bg-blue-100 dark:bg-blue-900/40 text-blue-700 dark:text-blue-300 text-xs rounded-lg"
                        >
                          {kw}
                        </span>
                      ))}
                    </div>
                  </div>

                  <div>
                    <label className="text-xs text-gray-500 dark:text-gray-400 uppercase font-medium mb-2 block">Sources</label>
                    <div className="flex flex-wrap gap-2">
                      {selectedAlert.sources.map((s) => (
                        <span 
                          key={s} 
                          className="px-3 py-1.5 bg-gray-100 dark:bg-slate-600 text-gray-700 dark:text-gray-300 text-sm rounded-lg capitalize"
                        >
                          {s}
                        </span>
                      ))}
                    </div>
                  </div>

                  {/* Product Suggestion Section */}
                  {getSuggestionForAlert(selectedAlert.id) ? (
                    <div className="pt-4 border-t border-gray-200 dark:border-slate-700">
                      <h4 className="font-semibold text-green-700 dark:text-green-400 mb-3 flex items-center gap-2">
                        <Sparkles className="h-4 w-4" />
                        AI Product Suggestion
                      </h4>
                      {(() => {
                        const sug = getSuggestionForAlert(selectedAlert.id)!;
                        return (
                          <div className="space-y-3 bg-green-50 dark:bg-green-900/20 rounded-lg p-4">
                            <div>
                              <p className="font-semibold text-gray-900 dark:text-white">{sug.product_name}</p>
                              <p className="text-sm text-gray-600 dark:text-gray-400">{sug.brand} • {sug.product_type}</p>
                            </div>
                            <div>
                              <p className="text-xs text-gray-500 dark:text-gray-400 mb-1">Key Ingredients</p>
                              <p className="text-sm text-gray-700 dark:text-gray-300">{sug.key_ingredients.join(', ')}</p>
                            </div>
                            <div className="flex items-center justify-between">
                              <span className="font-semibold text-gray-900 dark:text-white">{sug.price_range}</span>
                            </div>
                            <div>
                              <div className="flex justify-between text-xs text-gray-500 dark:text-gray-400 mb-1">
                                <span>Confidence Score</span>
                                <span className="font-medium text-green-700 dark:text-green-400">
                                  {Math.round(sug.confidence_score * 100)}%
                                </span>
                              </div>
                              <ProgressBar 
                                value={sug.confidence_score * 100} 
                                color="green" 
                              />
                            </div>

                            {/* Marketing Suggestions */}
                            {(sug.target_audience || sug.marketing_hook) && (
                              <div className="pt-3 border-t border-green-200 dark:border-green-800">
                                <p className="text-xs font-semibold text-green-700 dark:text-green-400 mb-2 flex items-center gap-1">
                                  <Target className="h-3 w-3" />
                                  Marketing Strategy
                                </p>
                                
                                {sug.target_audience && (
                                  <div className="mb-2">
                                    <p className="text-xs text-gray-500 dark:text-gray-400">Target Audience</p>
                                    <p className="text-sm text-gray-700 dark:text-gray-300">{sug.target_audience}</p>
                                  </div>
                                )}
                                
                                {sug.marketing_hook && (
                                  <div className="mb-2">
                                    <p className="text-xs text-gray-500 dark:text-gray-400">Campaign Hook</p>
                                    <p className="text-sm text-gray-700 dark:text-gray-300 italic">&quot;{sug.marketing_hook}&quot;</p>
                                  </div>
                                )}
                                
                                {sug.recommended_channels && sug.recommended_channels.length > 0 && (
                                  <div className="mb-2">
                                    <p className="text-xs text-gray-500 dark:text-gray-400">Recommended Channels</p>
                                    <div className="flex flex-wrap gap-1 mt-1">
                                      {sug.recommended_channels.map((channel, idx) => (
                                        <span key={idx} className="px-2 py-0.5 text-xs bg-blue-100 dark:bg-blue-900/40 text-blue-700 dark:text-blue-300 rounded-full">
                                          {channel}
                                        </span>
                                      ))}
                                    </div>
                                  </div>
                                )}
                                
                                {sug.content_themes && sug.content_themes.length > 0 && (
                                  <div className="mb-2">
                                    <p className="text-xs text-gray-500 dark:text-gray-400">Content Themes</p>
                                    <div className="flex flex-wrap gap-1 mt-1">
                                      {sug.content_themes.map((theme, idx) => (
                                        <span key={idx} className="px-2 py-0.5 text-xs bg-purple-100 dark:bg-purple-900/40 text-purple-700 dark:text-purple-300 rounded-full">
                                          {theme}
                                        </span>
                                      ))}
                                    </div>
                                  </div>
                                )}
                                
                                {sug.influencer_type && (
                                  <div className="mb-2">
                                    <p className="text-xs text-gray-500 dark:text-gray-400">Influencer Type</p>
                                    <p className="text-sm text-gray-700 dark:text-gray-300">{sug.influencer_type}</p>
                                  </div>
                                )}
                                
                                {sug.launch_strategy && (
                                  <div>
                                    <p className="text-xs text-gray-500 dark:text-gray-400">Launch Strategy</p>
                                    <p className="text-sm text-gray-700 dark:text-gray-300">{sug.launch_strategy}</p>
                                  </div>
                                )}
                              </div>
                            )}

                            {/* Export Actions */}
                            <div className="pt-3 border-t border-green-200 dark:border-green-800 mt-3" data-tour="export-actions">
                              <p className="text-xs text-gray-500 dark:text-gray-400 mb-2">Export Options</p>
                              <div className="grid grid-cols-2 gap-2">
                                <button
                                  onClick={() => downloadOpportunity(selectedAlert.id, 'json')}
                                  disabled={exporting}
                                  className="flex items-center justify-center gap-1.5 px-3 py-2 text-sm bg-white dark:bg-slate-700 border border-gray-200 dark:border-slate-600 rounded-lg hover:bg-gray-50 dark:hover:bg-slate-600 transition-colors disabled:opacity-50 dark:text-gray-300"
                                >
                                  <Download className="h-4 w-4" />
                                  JSON
                                </button>
                                <button
                                  onClick={() => downloadOpportunity(selectedAlert.id, 'csv')}
                                  disabled={exporting}
                                  className="flex items-center justify-center gap-1.5 px-3 py-2 text-sm bg-white dark:bg-slate-700 border border-gray-200 dark:border-slate-600 rounded-lg hover:bg-gray-50 dark:hover:bg-slate-600 transition-colors disabled:opacity-50 dark:text-gray-300"
                                >
                                  <Download className="h-4 w-4" />
                                  CSV
                                </button>
                                <button
                                  onClick={() => copyToClipboard(selectedAlert.id)}
                                  className="flex items-center justify-center gap-1.5 px-3 py-2 text-sm bg-white dark:bg-slate-700 border border-gray-200 dark:border-slate-600 rounded-lg hover:bg-gray-50 dark:hover:bg-slate-600 transition-colors dark:text-gray-300"
                                >
                                  {copied ? <Check className="h-4 w-4 text-green-600" /> : <Copy className="h-4 w-4" />}
                                  {copied ? 'Copied!' : 'Copy'}
                                </button>
                                <button
                                  onClick={() => setShowEmailModal(true)}
                                  className="flex items-center justify-center gap-1.5 px-3 py-2 text-sm bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
                                >
                                  <Mail className="h-4 w-4" />
                                  Email
                                </button>
                              </div>
                            </div>
                          </div>
                        );
                      })()}
                    </div>
                  ) : (
                    <div className="pt-4 border-t border-gray-200 dark:border-slate-700">
                      <Button
                        onClick={() => generateSuggestion(selectedAlert.id)}
                        loading={generatingFor === selectedAlert.id}
                        icon={Zap}
                        className="w-full"
                      >
                        Generate Product Suggestion
                      </Button>
                    </div>
                  )}
                </div>
              </Card>
            ) : (
              <Card className="text-center py-12">
                <div className="text-gray-400 dark:text-gray-500 mb-4">
                  <Radio className="h-12 w-12 mx-auto" />
                </div>
                <h3 className="font-medium text-gray-700 dark:text-gray-300 mb-1">No Alert Selected</h3>
                <p className="text-sm text-gray-500 dark:text-gray-400">
                  Click on an opportunity to view details and generate product suggestions.
                </p>
              </Card>
            )}
          </div>
        </div>
      </div>

      {/* Email Modal */}
      {showEmailModal && selectedAlert && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white dark:bg-slate-800 rounded-xl shadow-xl max-w-md w-full p-6">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white flex items-center gap-2">
                <Mail className="h-5 w-5 text-blue-600 dark:text-blue-400" />
                Email Opportunity
              </h3>
              <button
                onClick={() => setShowEmailModal(false)}
                className="text-gray-400 hover:text-gray-600 dark:hover:text-gray-300"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="space-y-4">
              <div>
                <p className="text-sm text-gray-600 dark:text-gray-300 mb-2">
                  Sending: <span className="font-medium">{selectedAlert.title}</span>
                </p>
                {getSuggestionForAlert(selectedAlert.id) && (
                  <p className="text-xs text-green-600 dark:text-green-400">
                    Includes AI product suggestion
                  </p>
                )}
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                  Recipient Email
                </label>
                <input
                  type="email"
                  value={emailAddress}
                  onChange={(e) => setEmailAddress(e.target.value)}
                  placeholder="colleague@company.com"
                  className="w-full border border-gray-300 dark:border-slate-600 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500 focus:border-blue-500 bg-white dark:bg-slate-700 dark:text-white dark:placeholder-gray-400"
                />
              </div>

              <div className="flex gap-3 pt-2">
                <button
                  onClick={() => setShowEmailModal(false)}
                  className="flex-1 px-4 py-2 border border-gray-300 dark:border-slate-600 rounded-lg text-gray-700 dark:text-gray-300 hover:bg-gray-50 dark:hover:bg-slate-700 transition-colors"
                >
                  Cancel
                </button>
                <button
                  onClick={sendEmail}
                  disabled={!emailAddress || !emailAddress.includes('@')}
                  className="flex-1 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
                >
                  <Mail className="h-4 w-4" />
                  Send Email
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Schedule Modal */}
      {showScheduleModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white dark:bg-slate-800 rounded-xl shadow-xl max-w-lg w-full p-6">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white flex items-center gap-2">
                <Clock className="h-5 w-5 text-orange-600 dark:text-orange-400" />
                Create Scheduled Scan
              </h3>
              <button
                onClick={() => setShowScheduleModal(false)}
                className="text-gray-400 hover:text-gray-600 dark:hover:text-gray-300"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="space-y-4">
              {/* Schedule Name */}
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                  Schedule Name
                </label>
                <input
                  type="text"
                  value={newScheduleName}
                  onChange={(e) => setNewScheduleName(e.target.value)}
                  placeholder="e.g., Daily Hair Care Scan"
                  className="w-full border border-gray-300 dark:border-slate-600 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500 focus:border-blue-500 bg-white dark:bg-slate-700 dark:text-white dark:placeholder-gray-400"
                />
              </div>

              {/* Schedule Type */}
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Frequency
                </label>
                <div className="grid grid-cols-3 gap-2">
                  {[
                    { id: 'hourly', label: 'Hourly' },
                    { id: 'daily', label: 'Daily' },
                    { id: 'weekly', label: 'Weekly' },
                  ].map((type) => (
                    <button
                      key={type.id}
                      onClick={() => setNewScheduleType(type.id)}
                      className={`py-2 px-4 rounded-lg text-sm font-medium transition-colors ${
                        newScheduleType === type.id
                          ? 'bg-blue-600 text-white'
                          : 'bg-gray-100 dark:bg-slate-600 text-gray-700 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-slate-500'
                      }`}
                    >
                      {type.label}
                    </button>
                  ))}
                </div>
              </div>

              {/* Time Selection */}
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                  Time
                </label>
                <input
                  type="time"
                  value={newScheduleTime}
                  onChange={(e) => setNewScheduleTime(e.target.value)}
                  className="w-full border border-gray-300 dark:border-slate-600 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500 focus:border-blue-500 bg-white dark:bg-slate-700 dark:text-white"
                />
              </div>

              {/* Weekly Day Selection */}
              {newScheduleType === 'weekly' && (
                <div>
                  <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                    Days
                  </label>
                  <div className="flex flex-wrap gap-2">
                    {['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'].map((day) => (
                      <button
                        key={day}
                        onClick={() => {
                          const dayLower = day.toLowerCase();
                          setNewScheduleDays(prev =>
                            prev.includes(dayLower)
                              ? prev.filter(d => d !== dayLower)
                              : [...prev, dayLower]
                          );
                        }}
                        className={`px-3 py-1.5 rounded-lg text-sm transition-colors ${
                          newScheduleDays.includes(day.toLowerCase())
                            ? 'bg-blue-600 text-white'
                            : 'bg-gray-100 dark:bg-slate-600 text-gray-700 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-slate-500'
                        }`}
                      >
                        {day.slice(0, 3)}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {/* Summary */}
              <div className="bg-gray-50 dark:bg-slate-700 rounded-lg p-3">
                <p className="text-sm text-gray-600 dark:text-gray-300">
                  <span className="font-medium">Will scan:</span> {selectedCategories.length} categories, {selectedSources.length} sources
                </p>
                <p className="text-sm text-gray-600 dark:text-gray-300">
                  <span className="font-medium">Depth:</span> {scanDepth} ({maxSignals} signals max)
                </p>
              </div>

              <div className="flex gap-3 pt-2">
                <button
                  onClick={() => setShowScheduleModal(false)}
                  className="flex-1 px-4 py-2 border border-gray-300 dark:border-slate-600 rounded-lg text-gray-700 dark:text-gray-300 hover:bg-gray-50 dark:hover:bg-slate-700 transition-colors"
                >
                  Cancel
                </button>
                <button
                  onClick={createSchedule}
                  disabled={!newScheduleName.trim()}
                  className="flex-1 px-4 py-2 bg-orange-600 dark:bg-orange-500 text-white rounded-lg hover:bg-orange-700 dark:hover:bg-orange-600 transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
                >
                  <Clock className="h-4 w-4" />
                  Create Schedule
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </Layout>
  );
}
