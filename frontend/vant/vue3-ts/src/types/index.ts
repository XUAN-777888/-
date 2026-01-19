// src/types/index.ts
export interface CaseItem {
  original_id: string
  name: string
  case_type: string
  case_code: string
  cover_url?: string
  project_info?: {
    id: string
    project_name: string
    project_number: string
  }
  plate_info?: {
    id: string
    business_name: string
  }
  case_type_icon: string
  download_count: number
  detail_summary: string
  create_time: string
  download_url?: string
}

export interface IGoods {
  title: string
  price: number
  express: string
  remain: number
  thumb: string[]
}

export interface TagItem {
  id: string
  tag_name: string
  plate?: string
  sort: number
  state: number
}

export interface BusinessSection {
  id: string
  business_name: string
  short?: string
  parent_id?: string
  sort: number
}

export interface Project {
  id: string
  project_name: string
  project_number: string
  project_type?: string
  create_time: string
}