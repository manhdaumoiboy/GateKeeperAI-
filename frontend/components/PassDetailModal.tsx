'use client';

import React from 'react';

export interface PassDetail {
  name: string;
  type: string;
  apartmentCode: string;
  statusText: string;
  entryTime?: string;
  approvedBy?: string;
  method?: string;
  phone?: string;
  creatorName?: string;
  createdAt?: string;
  validity?: string;
}

interface PassDetailModalProps {
  isOpen: boolean;
  onClose: () => void;
  data: PassDetail;
}

export function PassDetailModal({ isOpen, onClose, data }: PassDetailModalProps) {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50">
      <div className="bg-white rounded-3xl w-full max-w-[420px] shadow-xl overflow-hidden relative">
        
        {/* Close Button */}
        <button 
          onClick={onClose}
          className="absolute top-4 right-4 w-8 h-8 flex items-center justify-center rounded-full border border-gray-200 text-gray-500 hover:bg-gray-50 transition-colors"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>

        <div className="p-8">
          {/* Header */}
          <div className="flex flex-col items-center mb-8">
            <div className="w-12 h-12 bg-green-100 text-green-500 rounded-full flex items-center justify-center mb-4">
              <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 16l-4-4m0 0l4-4m-4 4h14m-5 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h7a3 3 0 013 3v1" />
              </svg>
            </div>
            <h2 className="text-xl font-bold text-slate-900 mb-1">{data.name}</h2>
            <p className="text-sm text-slate-500 mb-3">{data.type} &bull; Căn hộ {data.apartmentCode}</p>
            <span className="px-3 py-1 bg-green-100 text-green-700 text-xs font-bold uppercase rounded-md tracking-wide">
              {data.statusText}
            </span>
          </div>

          {/* Detail List */}
          <div className="space-y-4 mb-8">
            {data.entryTime && (
              <DetailRow icon="clock" label="Thời gian vào" value={data.entryTime} />
            )}
            {data.approvedBy && (
              <DetailRow icon="user-check" label="Người duyệt" value={data.approvedBy} />
            )}
            {data.method && (
              <DetailRow icon="scan" label="Phương thức" value={data.method} />
            )}
            {data.phone && (
              <DetailRow icon="phone" label="Số điện thoại" value={data.phone} />
            )}
            {data.apartmentCode && (
              <DetailRow icon="home" label="Căn hộ" value={data.apartmentCode} />
            )}
            {data.creatorName && (
              <DetailRow icon="user" label="Người tạo mã" value={data.creatorName} />
            )}
            {data.createdAt && (
              <DetailRow icon="calendar" label="Tạo lúc" value={data.createdAt} />
            )}
            {data.validity && (
              <DetailRow icon="hourglass" label="Hiệu lực" value={data.validity} />
            )}
          </div>

          <button 
            onClick={onClose}
            className="w-full bg-slate-900 hover:bg-slate-800 text-white font-medium py-3.5 rounded-xl transition-colors"
          >
            Đóng
          </button>
        </div>
      </div>
    </div>
  );
}

function DetailRow({ icon, label, value }: { icon: string, label: string, value: string }) {
  const getIcon = (type: string) => {
    switch (type) {
      case 'clock':
        return <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />;
      case 'user-check':
        return <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />;
      case 'scan':
        return <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v1m6 11h2m-6 0h-2v4m0-11v3m0 0h.01M12 12h4.01M16 20h4M4 12h4m12 0h.01M5 8h2a1 1 0 001-1V5a1 1 0 00-1-1H5a1 1 0 00-1 1v2a1 1 0 001 1zm14 0h2a1 1 0 001-1V5a1 1 0 00-1-1h-2a1 1 0 00-1 1v2a1 1 0 001 1zM5 20h2a1 1 0 001-1v-2a1 1 0 00-1-1H5a1 1 0 00-1 1v2a1 1 0 001 1z" />;
      case 'phone':
        return <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 5a2 2 0 012-2h3.28a1 1 0 01.948.684l1.498 4.493a1 1 0 01-.502 1.21l-2.257 1.13a11.042 11.042 0 005.516 5.516l1.13-2.257a1 1 0 011.21-.502l4.493 1.498a1 1 0 01.684.949V19a2 2 0 01-2 2h-1C9.716 21 3 14.284 3 6V5z" />;
      case 'home':
        return <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6" />;
      case 'user':
        return <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />;
      case 'calendar':
        return <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />;
      case 'hourglass':
        return <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />; // using clock for hourglass for simplicity
      default:
        return <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />;
    }
  };

  return (
    <div className="flex items-center justify-between text-sm">
      <div className="flex items-center space-x-3 text-slate-500">
        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
          {getIcon(icon)}
        </svg>
        <span>{label}</span>
      </div>
      <div className="font-medium text-slate-900">{value}</div>
    </div>
  );
}
