import { useState, useEffect } from 'react';
import Head from 'next/head';
import Link from 'next/link';
import Layout from '@/components/Layout';
import { useToast } from '@/components/Toast';
import { 
  StatCard, 
  Card, 
  Badge, 
  Button, 
  EmptyState,
  AlertCardSkeleton,
  CardSkeleton 
} from '@/components/ui';
import { 
  Radio, 
  TrendingUp, 
  AlertTriangle, 
  Zap,
  Package,
  BarChart3,
  ChevronRight,
  Sparkles,
  ArrowRight,
  Clock,
  Target,
  Users,
  Play
} from 'lucide-react';

// Types
interface Category {
  id: string;
  name: string;
  brand: string;
  description: string;
}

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
}

// Brand configuration with proper display names
const brandConfig: Record<string, { 
  name: string; 
  color: string; 
  bgColor: string; 
  borderColor: string;
  description: string;
}> = {
  'Man Matters': { 
    name: 'Man Matters', 
    color: 'text-blue-700', 
    bgColor: 'bg-blue-50',
    borderColor: 'border-l-blue-500',
    description: "Men's wellness & grooming"
  },
  'Be Bodywise': { 
    name: 'Be Bodywise', 
    color: 'text-purple-700', 
    bgColor: 'bg-purple-50',
    borderColor: 'border-l-purple-500',
    description: "Women's health & beauty"
  },
  'Little Joys': { 
    name: 'Little Joys', 
    color: 'text-orange-700', 
    bgColor: 'bg-orange-50',
    borderColor: 'border-l-orange-500',
    description: "Kids nutrition"
  },
  'Root Labs': { 
    name: 'Root Labs', 
    color: 'text-green-700', 
    bgColor: 'bg-green-50',
    borderColor: 'border-l-green-500',
    description: "Ayurvedic supplements"
  },
};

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

// Urgency badge configuration
const urgencyConfig: Record<string, { variant: 'error' | 'warning' | 'info' | 'success'; label: string }> = {
  critical: { variant: 'error', label: 'Critical' },
  high: { variant: 'warning', label: 'High Priority' },
  medium: { variant: 'info', label: 'Medium' },
  low: { variant: 'success', label: 'Low' },
};

export default function Home() {
  const [categories, setCategories] = useState<Category[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [suggestions, setSuggestions] = useState<Suggestion[]>([]);
  const [loading, setLoading] = useState(true);
  const [scanning, setScanning] = useState(false);
  const [showOnboarding, setShowOnboarding] = useState(false);
  const { addToast } = useToast();

  useEffect(() => {
    fetchData();
  }, []);

  useEffect(() => {
    // Show onboarding if no data
    if (!loading && alerts.length === 0) {
      setShowOnboarding(true);
    }
  }, [loading, alerts.length]);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [catRes, alertRes, sugRes] = await Promise.all([
        fetch('/api/categories'),
        fetch('/api/radar/alerts?limit=10'),
        fetch('/api/radar/suggestions?limit=5'),
      ]);
      
      if (catRes.ok) setCategories(await catRes.json());
      if (alertRes.ok) setAlerts(await alertRes.json());
      if (sugRes.ok) setSuggestions(await sugRes.json());
    } catch (error) {
      console.error('Failed to fetch data:', error);
      addToast({ 
        type: 'error', 
        title: 'Connection Error', 
        message: 'Failed to load data. Please try again.' 
      });
    }
    setLoading(false);
  };

  const seedDemoData = async () => {
    setScanning(true);
    try {
      const res = await fetch('/api/demo/seed', { method: 'POST' });
      if (res.ok) {
        await fetchData();
        setShowOnboarding(false);
        addToast({ 
          type: 'success', 
          title: 'Demo Data Loaded', 
          message: 'Sample opportunities and suggestions are now available.' 
        });
      }
    } catch (error) {
      addToast({ type: 'error', title: 'Error', message: 'Failed to load demo data.' });
    }
    setScanning(false);
  };

  const startScan = async () => {
    setScanning(true);
    addToast({ type: 'info', title: 'Scan Started', message: 'Analyzing consumer signals...' });
    try {
      await fetch('/api/radar/scan', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ categories: ['mm_hair', 'bw_hair', 'lj_kids'] }),
      });
      setTimeout(async () => {
        await fetchData();
        addToast({ type: 'success', title: 'Scan Complete', message: 'New opportunities detected!' });
        setScanning(false);
      }, 2000);
    } catch (error) {
      addToast({ type: 'error', title: 'Scan Failed', message: 'Please try again later.' });
      setScanning(false);
    }
  };

  // Group categories by brand
  const categoryGroups = categories.reduce((acc, cat) => {
    if (!acc[cat.brand]) acc[cat.brand] = [];
    acc[cat.brand].push(cat);
    return acc;
  }, {} as Record<string, Category[]>);

  return (
    <Layout>
      <Head>
        <title>Dashboard | Project Prism</title>
      </Head>

      {/* Welcome/Onboarding Section */}
      {showOnboarding && (
        <Card className="mb-8 bg-gradient-to-r from-blue-600 to-purple-600 text-white border-0" padding="lg">
          <div className="flex flex-col md:flex-row items-center gap-6">
            <div className="flex-1">
              <div className="flex items-center gap-2 mb-2">
                <Sparkles className="h-5 w-5" />
                <span className="text-blue-100 text-sm font-medium">Welcome to Project Prism</span>
              </div>
              <h2 className="text-2xl font-bold mb-2">
                Consumer Intelligence for Mosaic Wellness
              </h2>
              <p className="text-blue-100 mb-4">
                Discover unmet consumer needs, track emerging trends, and generate 
                AI-powered product suggestions across all Mosaic brands.
              </p>
              <div className="flex flex-wrap gap-3">
                <Button 
                  onClick={seedDemoData} 
                  loading={scanning}
                  variant="secondary"
                  icon={Play}
                >
                  Load Demo Data
                </Button>
                <Button 
                  onClick={() => setShowOnboarding(false)}
                  variant="ghost"
                  className="text-white hover:bg-white/10"
                >
                  Dismiss
                </Button>
              </div>
            </div>
            <div className="hidden md:flex items-center justify-center w-48 h-48">
              <div className="relative">
                <div className="absolute inset-0 bg-white/20 rounded-full blur-2xl" />
                <Radio className="relative h-24 w-24 text-white/80" />
              </div>
            </div>
          </div>
        </Card>
      )}

      {/* Stats Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <StatCard
          title="Active Alerts"
          value={alerts.length}
          subtitle="Opportunities detected"
          icon={AlertTriangle}
          color="orange"
          loading={loading}
          trend={alerts.length > 0 ? { value: 12, label: 'vs last week' } : undefined}
        />
        <StatCard
          title="Product Suggestions"
          value={suggestions.length}
          subtitle="AI-generated concepts"
          icon={Package}
          color="green"
          loading={loading}
        />
        <StatCard
          title="Categories"
          value={categories.length}
          subtitle="Across 4 brands"
          icon={BarChart3}
          color="blue"
          loading={loading}
        />
        <StatCard
          title="Brands Monitored"
          value={4}
          subtitle="Mosaic Wellness portfolio"
          icon={TrendingUp}
          color="purple"
          loading={loading}
        />
      </div>

      {/* Quick Actions */}
      <div className="flex flex-wrap gap-3 mb-8">
        <Button onClick={startScan} loading={scanning} icon={Radio}>
          {scanning ? 'Scanning...' : 'Run Opportunity Scan'}
        </Button>
        <Button onClick={seedDemoData} variant="secondary" icon={Zap} loading={scanning}>
          Load Demo Data
        </Button>
        <Link href="/radar">
          <Button variant="ghost" icon={ArrowRight}>
            View Full Radar
          </Button>
        </Link>
      </div>

      {/* Main Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Brand Categories Sidebar */}
        <div className="lg:col-span-1 space-y-4">
          <div className="flex items-center justify-between mb-2">
            <h2 className="text-lg font-semibold text-gray-900">Brand Portfolio</h2>
            <Badge variant="info">{Object.keys(categoryGroups).length} brands</Badge>
          </div>
          
          {loading ? (
            <div className="space-y-4">
              {[1, 2, 3, 4].map((i) => <CardSkeleton key={i} />)}
            </div>
          ) : (
            <div className="space-y-3">
              {Object.entries(categoryGroups).map(([brand, cats]) => {
                const config = brandConfig[brand] || brandConfig['Man Matters'];
                return (
                  <Card 
                    key={brand} 
                    hover 
                    className={`border-l-4 ${config.borderColor}`}
                    padding="sm"
                  >
                    <div className="flex items-start justify-between mb-2">
                      <div>
                        <h3 className={`font-semibold ${config.color}`}>{brand}</h3>
                        <p className="text-xs text-gray-500">{config.description}</p>
                      </div>
                      <Badge variant="default">{cats.length}</Badge>
                    </div>
                    <div className="space-y-1">
                      {cats.slice(0, 3).map((cat) => (
                        <div 
                          key={cat.id} 
                          className="text-sm text-gray-600 flex items-center gap-2 py-1 px-2 rounded hover:bg-gray-50 transition-colors cursor-pointer"
                        >
                          <ChevronRight className="h-3 w-3 text-gray-400" />
                          {categoryLabels[cat.id] || cat.name}
                        </div>
                      ))}
                      {cats.length > 3 && (
                        <p className="text-xs text-gray-400 pl-5">
                          +{cats.length - 3} more
                        </p>
                      )}
                    </div>
                  </Card>
                );
              })}
            </div>
          )}
        </div>

        {/* Opportunities & Suggestions */}
        <div className="lg:col-span-2 space-y-8">
          {/* Recent Opportunities */}
          <section>
            <div className="flex items-center justify-between mb-4">
              <div>
                <h2 className="text-lg font-semibold text-gray-900">Recent Opportunities</h2>
                <p className="text-sm text-gray-500">Consumer pain points & emerging trends</p>
              </div>
              <Link href="/radar" className="text-blue-600 hover:text-blue-700 text-sm font-medium flex items-center gap-1">
                View all <ArrowRight className="h-4 w-4" />
              </Link>
            </div>
            
            {loading ? (
              <div className="space-y-4">
                {[1, 2, 3].map((i) => <AlertCardSkeleton key={i} />)}
              </div>
            ) : alerts.length === 0 ? (
              <Card>
                <EmptyState
                  icon={Radio}
                  title="No opportunities detected yet"
                  description="Run an opportunity scan or load demo data to see consumer insights and product opportunities."
                  action={{ label: 'Load Demo Data', onClick: seedDemoData, loading: scanning }}
                />
              </Card>
            ) : (
              <div className="space-y-4">
                {alerts.slice(0, 5).map((alert) => {
                  const urgency = urgencyConfig[alert.urgency] || urgencyConfig.medium;
                  return (
                    <Card key={alert.id} hover className="group">
                      <div className="flex items-start justify-between gap-4 mb-3">
                        <div className="flex items-start gap-3">
                          <div className={`p-2 rounded-lg ${
                            alert.opportunity_type === 'pain_point' ? 'bg-red-100' :
                            alert.opportunity_type === 'emerging_trend' ? 'bg-green-100' : 'bg-yellow-100'
                          }`}>
                            {alert.opportunity_type === 'pain_point' ? (
                              <AlertTriangle className="h-4 w-4 text-red-600" />
                            ) : alert.opportunity_type === 'emerging_trend' ? (
                              <TrendingUp className="h-4 w-4 text-green-600" />
                            ) : (
                              <Target className="h-4 w-4 text-yellow-600" />
                            )}
                          </div>
                          <div>
                            <h3 className="font-semibold text-gray-900 group-hover:text-blue-600 transition-colors">
                              {alert.title}
                            </h3>
                            <p className="text-sm text-gray-500 mt-0.5">
                              {categoryLabels[alert.category] || alert.category}
                            </p>
                          </div>
                        </div>
                        <Badge variant={urgency.variant} pulse={alert.urgency === 'critical'}>
                          {urgency.label}
                        </Badge>
                      </div>
                      
                      <p className="text-sm text-gray-600 mb-3 leading-relaxed">
                        {alert.pain_point}
                      </p>
                      
                      <div className="flex flex-wrap gap-2 mb-3">
                        {alert.keywords.slice(0, 4).map((kw) => (
                          <span 
                            key={kw} 
                            className="px-2 py-1 bg-gray-100 text-gray-600 text-xs rounded-lg"
                          >
                            {kw}
                          </span>
                        ))}
                        {alert.keywords.length > 4 && (
                          <span className="px-2 py-1 text-gray-400 text-xs">
                            +{alert.keywords.length - 4} more
                          </span>
                        )}
                      </div>
                      
                      <div className="flex items-center justify-between pt-3 border-t border-gray-100">
                        <div className="flex items-center gap-4 text-xs text-gray-500">
                          <span className="flex items-center gap-1">
                            <Users className="h-3 w-3" />
                            {alert.signal_count} signals
                          </span>
                          <span className="flex items-center gap-1">
                            <Clock className="h-3 w-3" />
                            Just now
                          </span>
                        </div>
                        <div className="flex gap-1">
                          {alert.sources.map((s) => (
                            <span 
                              key={s} 
                              className="px-2 py-0.5 bg-gray-200 rounded text-xs capitalize"
                            >
                              {s}
                            </span>
                          ))}
                        </div>
                      </div>
                    </Card>
                  );
                })}
              </div>
            )}
          </section>

          {/* Product Suggestions */}
          {suggestions.length > 0 && (
            <section>
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h2 className="text-lg font-semibold text-gray-900">AI Product Suggestions</h2>
                  <p className="text-sm text-gray-500">Generated from detected opportunities</p>
                </div>
                <Badge variant="success" pulse>
                  <Zap className="h-3 w-3 mr-1" />
                  AI Powered
                </Badge>
              </div>
              
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {suggestions.map((sug) => (
                  <Card key={sug.alert_id} hover className="border-l-4 border-l-green-500">
                    <div className="flex items-start justify-between mb-2">
                      <div>
                        <h3 className="font-semibold text-gray-900">{sug.product_name}</h3>
                        <p className="text-sm text-gray-500">{sug.brand} • {sug.product_type}</p>
                      </div>
                      <div className="text-right">
                        <span className="text-lg font-bold text-green-600">
                          {Math.round(sug.confidence_score * 100)}%
                        </span>
                        <p className="text-xs text-gray-400">confidence</p>
                      </div>
                    </div>
                    
                    <div className="mb-3">
                      <p className="text-xs text-gray-500 mb-1">Key Ingredients</p>
                      <p className="text-sm text-gray-700">
                        {sug.key_ingredients.join(', ')}
                      </p>
                    </div>
                    
                    <div className="flex items-center justify-between pt-3 border-t border-gray-100">
                      <span className="font-semibold text-gray-900">{sug.price_range}</span>
                      <Button variant="ghost" size="sm">
                        View Details <ArrowRight className="h-3 w-3 ml-1" />
                      </Button>
                    </div>
                  </Card>
                ))}
              </div>
            </section>
          )}
        </div>
      </div>
    </Layout>
  );
}
