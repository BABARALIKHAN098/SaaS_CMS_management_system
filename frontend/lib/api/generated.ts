export interface PublicTenantBranding {
  name: string;
  logo_url: string | null;
  primary_color: string;
  login_background_url: string | null;
}

export interface LoginProfile {
  full_name: string;
  registration_number: string;
  tenant_name: string;
}

export interface TokenPair {
  access_token: string;
  refresh_token: string;
  profile: LoginProfile;
}

export interface PublicTheme {
  name: string;
  logo_url: string | null;
  primary_color: string;
  login_background_url: string | null;
}

export interface Dashboard {
  full_name: string;
  registration_number: string;
  current_term_name: string | null;
  enrolled_courses: number;
  overall_attendance_percent: number | null;
  at_risk_courses: Array<{ course_code: string; title: string; percent: number }>;
}

export interface ApiError {
  code: string;
  message: string;
  request_id: string;
}
