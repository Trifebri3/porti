export type CategoryKey =
  | 'achievement'
  | 'campus_pro'
  | 'real_project'
  | 'pro_activity'
  | 'social_impact'
  | 'other_activity';

export interface Evidence {
  id: number;
  item_id: number;
  filename: string;
  original_name: string;
  file_url: string;
  file_type: 'image' | 'pdf' | 'doc' | 'link';
  file_size: number;
  caption?: string | null;
  created_at?: string;
}

export interface PortfolioItem {
  id: number;
  category: CategoryKey;
  title: string;
  raw_title?: string | null;
  subtitle?: string | null;
  organization?: string | null;
  role?: string | null;
  date_start?: string | null;
  date_end?: string | null;
  status: string;
  raw_description?: string | null;
  professional_description?: string | null;
  impact_metrics?: string | null;
  tech_stack: string[];
  tags: string[];
  project_url?: string | null;
  repo_url?: string | null;
  certificate_url?: string | null;
  related_project_id?: number | null;
  pos_x: number;
  pos_y: number;
  card_color?: string | null;
  is_featured: boolean;
  linkedin_status: string;
  linkedin_post_url?: string | null;
  created_at?: string;
  updated_at?: string;
  evidences: Evidence[];
}

export interface LinkedInPost {
  id: number;
  item_id?: number | null;
  content: string;
  ai_provider: string;
  ai_model?: string | null;
  tone: string;
  language: string;
  visibility: string;
  image_evidence_id?: number | null;
  status: 'draft' | 'scheduled' | 'publishing' | 'posted' | 'failed';
  scheduled_at?: string | null;
  published_at?: string | null;
  linkedin_post_urn?: string | null;
  linkedin_post_url?: string | null;
  error_message?: string | null;
  created_at?: string;
}

export interface HealthStatus {
  status: string;
  ollama: {
    available: boolean;
    base_url: string;
    default_model: string;
    models: string[];
    message: string;
  };
  gemini: {
    available: boolean;
    model: string;
    message: string;
  };
  linkedin: {
    connected: boolean;
    has_oauth_app: boolean;
    person_urn: string;
    profile_name: string;
    message: string;
  };
  custom_model?: {
    available: boolean;
    model_name: string;
    version: string | null;
    sample_count: number;
    current_dataset_count: number;
    vocab_size: number;
    category_accuracy: number;
    duration_ms: number;
    trained_at: string | null;
    message: string;
  };
}

export interface TrainingSample {
  id: number;
  task_type: 'linkedin_post' | 'rebrand' | 'category_classify';
  category: CategoryKey;
  tone: string;
  language: string;
  input_text: string;
  output_text: string;
  tags: string[];
  source: string;
  created_at?: string;
}

export interface UserAccount {
  id: number;
  full_name: string;
  email: string;
  role: string;
  created_at?: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: UserAccount;
}

export interface TrainedModelRun {
  id: number;
  model_name: string;
  version: string;
  sample_count: number;
  vocab_size: number;
  category_accuracy: number;
  duration_ms: number;
  artifact_path?: string | null;
  status: string;
  notes?: string | null;
  created_at?: string;
}

export interface DashboardSummary {
  total_items: number;
  counts: Record<CategoryKey, number>;
  total_evidences: number;
  posts_posted: number;
  posts_scheduled: number;
  posts_draft: number;
}

export interface AIRebrandResult {
  professional_title: string;
  subtitle: string;
  professional_description: string;
  suggested_metrics: string;
  suggested_tags: string[];
  provider_used: string;
  model_used: string;
}

export const CATEGORY_META: Record<
  CategoryKey,
  {
    label: string;
    shortLabel: string;
    pillarNumber: string;
    description: string;
    badgeClass: string;
    accentBorder: string;
    accentBg: string;
  }
> = {
  achievement: {
    label: 'Pencapaian',
    shortLabel: 'Pencapaian',
    pillarNumber: '01',
    description: 'Penghargaan, sertifikasi, lomba & prestasi.',
    badgeClass: 'bg-amber-50 text-amber-700 border-amber-200',
    accentBorder: 'border-amber-200',
    accentBg: 'bg-amber-50/70',
  },
  campus_pro: {
    label: 'Project Kampus (Pro)',
    shortLabel: 'Kampus → Pro',
    pillarNumber: '02',
    description: 'Project kuliah yang di-branding profesional.',
    badgeClass: 'bg-violet-50 text-violet-700 border-violet-200',
    accentBorder: 'border-violet-200',
    accentBg: 'bg-violet-50/70',
  },
  real_project: {
    label: 'Real Project & Startup',
    shortLabel: 'Real & Startup',
    pillarNumber: '03',
    description: 'Produk nyata, klien, freelance & startup.',
    badgeClass: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    accentBorder: 'border-emerald-200',
    accentBg: 'bg-emerald-50/70',
  },
  pro_activity: {
    label: 'Aktivitas Profesional',
    shortLabel: 'Aktivitas Pro',
    pillarNumber: '04',
    description: 'Speaker, mentoring, komunitas & networking.',
    badgeClass: 'bg-sky-50 text-sky-700 border-sky-200',
    accentBorder: 'border-sky-200',
    accentBg: 'bg-sky-50/70',
  },
  social_impact: {
    label: 'Social Impact',
    shortLabel: 'Social Impact',
    pillarNumber: '05',
    description: 'Volunteering, pengabdian masyarakat, edukasi & aksi sosial.',
    badgeClass: 'bg-rose-50 text-rose-700 border-rose-200',
    accentBorder: 'border-rose-200',
    accentBg: 'bg-rose-50/70',
  },
  other_activity: {
    label: 'Aktivitas Lainnya',
    shortLabel: 'Lainnya',
    pillarNumber: '06',
    description: 'Organisasi, kepanitiaan, workshop & pengembangan diri.',
    badgeClass: 'bg-slate-100 text-slate-700 border-slate-200',
    accentBorder: 'border-slate-200',
    accentBg: 'bg-slate-100/80',
  },
};
