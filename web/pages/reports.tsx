import { useState, useEffect, useRef } from 'react';
import Head from 'next/head';
import jsPDF from 'jspdf';
import html2canvas from 'html2canvas';
import Layout from '@/components/Layout';
import { useToast } from '@/components/Toast';
import { 
  Card, 
  Badge, 
  Button, 
  EmptyState,
  CardSkeleton,
  ProgressBar
} from '@/components/ui';
import { 
  FileText, 
  Plus,
  Clock,
  CheckCircle,
  XCircle,
  Loader,
  Download,
  X,
  AlertTriangle,
  BarChart3,
  Calendar
} from 'lucide-react';

interface Category {
  id: string;
  name: string;
  brand: string;
}

interface Report {
  job_id: string;
  status: string;
  category: string;
  progress: number;
  result_url: string | null;
  error: string | null;
  created_at: string;
  updated_at: string;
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

// Status configuration
const statusConfig: Record<string, { 
  icon: React.ReactNode; 
  variant: 'default' | 'info' | 'success' | 'warning' | 'error';
  label: string;
}> = {
  pending: { 
    icon: <Clock className="h-4 w-4" />, 
    variant: 'default', 
    label: 'Pending' 
  },
  queued: { 
    icon: <Clock className="h-4 w-4" />, 
    variant: 'warning', 
    label: 'Queued' 
  },
  running: { 
    icon: <Loader className="h-4 w-4 animate-spin" />, 
    variant: 'info', 
    label: 'Running' 
  },
  completed: { 
    icon: <CheckCircle className="h-4 w-4" />, 
    variant: 'success', 
    label: 'Completed' 
  },
  failed: { 
    icon: <XCircle className="h-4 w-4" />, 
    variant: 'error', 
    label: 'Failed' 
  },
};

export default function ReportsPage() {
  const [categories, setCategories] = useState<Category[]>([]);
  const [reports, setReports] = useState<Report[]>([]);
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [selectedCategory, setSelectedCategory] = useState<string>('');
  const [showModal, setShowModal] = useState(false);
  const { addToast } = useToast();

  useEffect(() => {
    fetchData();
    // Poll for status updates
    const interval = setInterval(fetchReports, 5000);
    return () => clearInterval(interval);
  }, []);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [catRes, repRes] = await Promise.all([
        fetch('/api/categories'),
        fetch('/api/reports?limit=20'),
      ]);
      
      if (catRes.ok) setCategories(await catRes.json());
      if (repRes.ok) setReports(await repRes.json());
    } catch (error) {
      console.error('Failed to fetch:', error);
      addToast({ type: 'error', title: 'Error', message: 'Failed to load reports' });
    }
    setLoading(false);
  };

  const fetchReports = async () => {
    try {
      const res = await fetch('/api/reports?limit=20');
      if (res.ok) {
        const newReports = await res.json();
        // Check for newly completed reports
        newReports.forEach((newRep: Report) => {
          const oldRep = reports.find(r => r.job_id === newRep.job_id);
          if (oldRep?.status === 'running' && newRep.status === 'completed') {
            addToast({ 
              type: 'success', 
              title: 'Report Ready', 
              message: `${categoryLabels[newRep.category] || newRep.category} report is ready to download.` 
            });
          }
        });
        setReports(newReports);
      }
    } catch (error) {
      console.error('Failed to fetch reports:', error);
    }
  };

  const downloadReport = async (jobId: string, category: string) => {
    try {
      const res = await fetch(`/api/reports/${jobId}/data`);
      if (!res.ok) {
        addToast({ type: 'error', title: 'Error', message: 'Failed to download report' });
        return;
      }
      
      const data = await res.json();
      
      // Generate formatted HTML report
      const htmlContent = `
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Project Prism Report - ${data.category_name}</title>
  <style>
    * { margin: 0; padding: 0; box-sizing: border-box; }
    body { 
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
      line-height: 1.6;
      color: #1f2937;
      max-width: 800px;
      margin: 0 auto;
      padding: 40px 20px;
      background: #f9fafb;
    }
    .header {
      background: linear-gradient(135deg, #3b82f6, #8b5cf6);
      color: white;
      padding: 32px;
      border-radius: 16px;
      margin-bottom: 32px;
    }
    .header h1 { font-size: 28px; margin-bottom: 8px; }
    .header .subtitle { opacity: 0.9; font-size: 16px; }
    .header .meta { margin-top: 16px; font-size: 14px; opacity: 0.8; }
    .card {
      background: white;
      border-radius: 12px;
      padding: 24px;
      margin-bottom: 24px;
      box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    }
    .card h2 { 
      font-size: 18px; 
      color: #374151; 
      margin-bottom: 16px;
      padding-bottom: 12px;
      border-bottom: 2px solid #e5e7eb;
    }
    .stats-grid {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 16px;
    }
    .stat {
      text-align: center;
      padding: 16px;
      background: #f3f4f6;
      border-radius: 8px;
    }
    .stat-value { font-size: 32px; font-weight: bold; color: #3b82f6; }
    .stat-label { font-size: 12px; color: #6b7280; margin-top: 4px; }
    .insight {
      padding: 16px;
      border-left: 4px solid #3b82f6;
      background: #f8fafc;
      margin-bottom: 16px;
      border-radius: 0 8px 8px 0;
    }
    .insight.pain_point { border-left-color: #ef4444; }
    .insight.emerging_trend { border-left-color: #22c55e; }
    .insight.unmet_need { border-left-color: #f59e0b; }
    .insight-type {
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.5px;
      color: #6b7280;
      margin-bottom: 4px;
    }
    .insight-title { font-weight: 600; margin-bottom: 8px; }
    .insight-desc { color: #4b5563; font-size: 14px; }
    .insight-meta { 
      display: flex; 
      gap: 16px; 
      margin-top: 12px; 
      font-size: 12px; 
      color: #6b7280; 
    }
    .recommendation {
      display: flex;
      align-items: flex-start;
      gap: 12px;
      padding: 12px 0;
      border-bottom: 1px solid #e5e7eb;
    }
    .recommendation:last-child { border-bottom: none; }
    .recommendation-num {
      width: 24px;
      height: 24px;
      background: #3b82f6;
      color: white;
      border-radius: 50%;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 12px;
      font-weight: bold;
      flex-shrink: 0;
    }
    .footer {
      text-align: center;
      padding: 24px;
      color: #9ca3af;
      font-size: 12px;
    }
    @media print {
      body { background: white; padding: 20px; }
      .card { box-shadow: none; border: 1px solid #e5e7eb; }
    }
  </style>
</head>
<body>
  <div class="header">
    <h1>📊 ${data.category_name} Market Intelligence Report</h1>
    <div class="subtitle">${data.brand}</div>
    <div class="meta">
      Generated: ${new Date(data.generated_at).toLocaleDateString('en-US', { 
        weekday: 'long', 
        year: 'numeric', 
        month: 'long', 
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
      })}
    </div>
  </div>

  <div class="card">
    <h2>📈 Summary Statistics</h2>
    <div class="stats-grid">
      <div class="stat">
        <div class="stat-value">${data.summary.total_signals}</div>
        <div class="stat-label">Total Signals</div>
      </div>
      <div class="stat">
        <div class="stat-value">${data.summary.pain_points}</div>
        <div class="stat-label">Pain Points</div>
      </div>
      <div class="stat">
        <div class="stat-value">${data.summary.trends}</div>
        <div class="stat-label">Trends</div>
      </div>
      <div class="stat">
        <div class="stat-value">${data.summary.unmet_needs}</div>
        <div class="stat-label">Unmet Needs</div>
      </div>
    </div>
  </div>

  <div class="card">
    <h2>🎯 Top Insights</h2>
    ${data.top_insights.map((insight: any) => `
      <div class="insight ${insight.type}">
        <div class="insight-type">${insight.type.replace('_', ' ')}</div>
        <div class="insight-title">${insight.title}</div>
        <div class="insight-desc">${insight.description}</div>
        <div class="insight-meta">
          <span>📊 ${insight.signal_count} signals</span>
          <span>⚡ ${insight.urgency} priority</span>
        </div>
      </div>
    `).join('')}
  </div>

  <div class="card">
    <h2>💡 Recommendations</h2>
    ${data.recommendations.map((rec: string, i: number) => `
      <div class="recommendation">
        <div class="recommendation-num">${i + 1}</div>
        <div>${rec}</div>
      </div>
    `).join('')}
  </div>

  <div class="footer">
    <p>Generated by Project Prism — Consumer Intelligence Engine for Mosaic Wellness</p>
    <p>Report ID: ${data.job_id}</p>
  </div>
</body>
</html>`;

      // Create hidden container for PDF generation
      const container = document.createElement('div');
      container.innerHTML = htmlContent;
      container.style.position = 'absolute';
      container.style.left = '-9999px';
      container.style.top = '0';
      container.style.width = '800px';
      document.body.appendChild(container);

      // Wait for content to render
      await new Promise(resolve => setTimeout(resolve, 100));

      try {
        // Capture as canvas
        const canvas = await html2canvas(container, {
          scale: 2,
          useCORS: true,
          logging: false,
          backgroundColor: '#f9fafb'
        });

        // Calculate PDF dimensions
        const imgWidth = 210; // A4 width in mm
        const pageHeight = 297; // A4 height in mm
        const imgHeight = (canvas.height * imgWidth) / canvas.width;
        let heightLeft = imgHeight;
        let position = 0;

        // Create PDF
        const pdf = new jsPDF('p', 'mm', 'a4');
        const imgData = canvas.toDataURL('image/png');

        // Add first page
        pdf.addImage(imgData, 'PNG', 0, position, imgWidth, imgHeight);
        heightLeft -= pageHeight;

        // Add subsequent pages if needed
        while (heightLeft > 0) {
          position = heightLeft - imgHeight;
          pdf.addPage();
          pdf.addImage(imgData, 'PNG', 0, position, imgWidth, imgHeight);
          heightLeft -= pageHeight;
        }

        // Download PDF
        pdf.save(`Prism_Report_${data.category_name.replace(/\s+/g, '_')}_${new Date().toISOString().split('T')[0]}.pdf`);
        
        addToast({ type: 'success', title: 'Downloaded', message: 'PDF report downloaded successfully!' });
      } finally {
        document.body.removeChild(container);
      }
    } catch (error) {
      console.error('Download error:', error);
      addToast({ type: 'error', title: 'Error', message: 'Failed to download report' });
    }
  };

  const createReport = async () => {
    if (!selectedCategory) return;
    
    setCreating(true);
    try {
      const res = await fetch('/api/reports', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          category: selectedCategory,
          max_pages: 2,
        }),
      });
      
      if (res.ok) {
        setShowModal(false);
        setSelectedCategory('');
        fetchReports();
        addToast({ 
          type: 'success', 
          title: 'Report Queued', 
          message: 'Your report is being generated. This may take a few minutes.' 
        });
      } else {
        addToast({ type: 'error', title: 'Error', message: 'Failed to create report' });
      }
    } catch (error) {
      addToast({ type: 'error', title: 'Error', message: 'Failed to create report' });
    }
    setCreating(false);
  };

  // Group categories by brand
  const categoryGroups = categories.reduce((acc, cat) => {
    if (!acc[cat.brand]) acc[cat.brand] = [];
    acc[cat.brand].push(cat);
    return acc;
  }, {} as Record<string, Category[]>);

  const formatDate = (dateStr: string) => {
    const date = new Date(dateStr);
    return date.toLocaleDateString('en-US', { 
      month: 'short', 
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  // Stats
  const completedCount = reports.filter(r => r.status === 'completed').length;
  const runningCount = reports.filter(r => r.status === 'running').length;
  const failedCount = reports.filter(r => r.status === 'failed').length;

  return (
    <Layout>
      <Head>
        <title>Reports | Project Prism</title>
      </Head>

      {/* Page Header */}
      <div className="mb-8">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-3">
              <div className="p-2 bg-blue-100 rounded-lg">
                <FileText className="h-6 w-6 text-blue-600" />
              </div>
              Reports
            </h1>
            <p className="text-gray-500 mt-1">Generate market intelligence reports</p>
          </div>
          <Button onClick={() => setShowModal(true)} icon={Plus}>
            New Report
          </Button>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-6">
        <Card padding="sm" className="text-center">
          <p className="text-2xl font-bold text-gray-900">{reports.length}</p>
          <p className="text-xs text-gray-500">Total Reports</p>
        </Card>
        <Card padding="sm" className="text-center border-l-4 border-l-green-500">
          <p className="text-2xl font-bold text-green-600">{completedCount}</p>
          <p className="text-xs text-gray-500">Completed</p>
        </Card>
        <Card padding="sm" className="text-center border-l-4 border-l-blue-500">
          <p className="text-2xl font-bold text-blue-600">{runningCount}</p>
          <p className="text-xs text-gray-500">In Progress</p>
        </Card>
        <Card padding="sm" className="text-center border-l-4 border-l-red-500">
          <p className="text-2xl font-bold text-red-600">{failedCount}</p>
          <p className="text-xs text-gray-500">Failed</p>
        </Card>
      </div>

      {/* Reports List */}
      <Card>
        {loading ? (
          <div className="space-y-4 p-2">
            {[1, 2, 3].map((i) => <CardSkeleton key={i} />)}
          </div>
        ) : reports.length === 0 ? (
          <EmptyState
            icon={FileText}
            title="No reports generated yet"
            description="Generate your first market intelligence report by selecting a product category."
            action={{ label: 'Create First Report', onClick: () => setShowModal(true) }}
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-gray-200">
                  <th className="text-left py-3 px-4 text-xs font-semibold text-gray-500 uppercase tracking-wider">Status</th>
                  <th className="text-left py-3 px-4 text-xs font-semibold text-gray-500 uppercase tracking-wider">Category</th>
                  <th className="text-left py-3 px-4 text-xs font-semibold text-gray-500 uppercase tracking-wider hidden sm:table-cell">Created</th>
                  <th className="text-left py-3 px-4 text-xs font-semibold text-gray-500 uppercase tracking-wider">Progress</th>
                  <th className="text-right py-3 px-4 text-xs font-semibold text-gray-500 uppercase tracking-wider">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {reports.map((report) => {
                  const status = statusConfig[report.status] || statusConfig.pending;
                  
                  return (
                    <tr key={report.job_id} className="hover:bg-gray-50 transition-colors">
                      <td className="py-4 px-4">
                        <div className="flex items-center gap-2">
                          <span className={`${
                            report.status === 'running' ? 'text-blue-500' :
                            report.status === 'completed' ? 'text-green-500' :
                            report.status === 'failed' ? 'text-red-500' : 'text-gray-400'
                          }`}>
                            {status.icon}
                          </span>
                          <Badge variant={status.variant}>
                            {status.label}
                          </Badge>
                        </div>
                      </td>
                      <td className="py-4 px-4">
                        <div>
                          <span className="font-medium text-gray-900">
                            {categoryLabels[report.category] || report.category}
                          </span>
                          <p className="text-xs text-gray-500 sm:hidden mt-0.5">
                            {formatDate(report.created_at)}
                          </p>
                        </div>
                      </td>
                      <td className="py-4 px-4 text-sm text-gray-500 hidden sm:table-cell">
                        <div className="flex items-center gap-1.5">
                          <Calendar className="h-3.5 w-3.5" />
                          {formatDate(report.created_at)}
                        </div>
                      </td>
                      <td className="py-4 px-4">
                        {report.status === 'running' ? (
                          <div className="w-32">
                            <div className="flex justify-between text-xs text-gray-500 mb-1">
                              <span>Progress</span>
                              <span>{report.progress}%</span>
                            </div>
                            <ProgressBar value={report.progress} color="blue" />
                          </div>
                        ) : report.error ? (
                          <div className="flex items-center gap-1.5 text-sm text-red-600">
                            <AlertTriangle className="h-3.5 w-3.5" />
                            <span className="truncate max-w-[150px]">{report.error}</span>
                          </div>
                        ) : report.status === 'completed' ? (
                          <span className="text-sm text-green-600 flex items-center gap-1">
                            <CheckCircle className="h-3.5 w-3.5" />
                            Ready
                          </span>
                        ) : (
                          <span className="text-sm text-gray-400">—</span>
                        )}
                      </td>
                      <td className="py-4 px-4 text-right">
                        {report.status === 'completed' && report.result_url ? (
                          <Button
                            variant="ghost"
                            size="sm"
                            icon={Download}
                            onClick={() => downloadReport(report.job_id, report.category)}
                          >
                            <span className="hidden sm:inline">Download</span>
                          </Button>
                        ) : (
                          <span className="text-gray-300">—</span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {/* Modal */}
      {showModal && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div 
            className="bg-white rounded-2xl shadow-2xl w-full max-w-md animate-in slide-in-from-bottom-4 duration-200"
            onClick={(e) => e.stopPropagation()}
          >
            {/* Modal Header */}
            <div className="flex items-center justify-between p-6 border-b border-gray-100">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-blue-100 rounded-lg">
                  <BarChart3 className="h-5 w-5 text-blue-600" />
                </div>
                <h2 className="text-lg font-semibold text-gray-900">Create New Report</h2>
              </div>
              <button 
                onClick={() => setShowModal(false)}
                className="text-gray-400 hover:text-gray-600 p-1 rounded-lg hover:bg-gray-100 transition-colors"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            {/* Modal Body */}
            <div className="p-6">
              <div className="mb-5">
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Select Category
                </label>
                <select
                  value={selectedCategory}
                  onChange={(e) => setSelectedCategory(e.target.value)}
                  className="w-full border border-gray-300 rounded-lg px-4 py-2.5 text-gray-900 focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-colors"
                >
                  <option value="">Choose a category...</option>
                  {Object.entries(categoryGroups).map(([brand, cats]) => (
                    <optgroup key={brand} label={brand}>
                      {cats.map((cat) => (
                        <option key={cat.id} value={cat.id}>
                          {categoryLabels[cat.id] || cat.name}
                        </option>
                      ))}
                    </optgroup>
                  ))}
                </select>
              </div>

              <div className="bg-amber-50 border border-amber-200 rounded-lg p-4 mb-5">
                <div className="flex items-start gap-3">
                  <AlertTriangle className="h-5 w-5 text-amber-600 flex-shrink-0 mt-0.5" />
                  <div>
                    <p className="text-sm font-medium text-amber-800">Processing Time</p>
                    <p className="text-sm text-amber-700 mt-0.5">
                      Report generation may take several minutes due to data scraping. 
                      You&apos;ll receive a notification when complete.
                    </p>
                  </div>
                </div>
              </div>
            </div>

            {/* Modal Footer */}
            <div className="flex justify-end gap-3 p-6 border-t border-gray-100 bg-gray-50 rounded-b-2xl">
              <Button variant="secondary" onClick={() => setShowModal(false)}>
                Cancel
              </Button>
              <Button
                onClick={createReport}
                disabled={!selectedCategory}
                loading={creating}
              >
                Generate Report
              </Button>
            </div>
          </div>
        </div>
      )}
    </Layout>
  );
}
