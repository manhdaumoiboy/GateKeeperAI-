'use client';

import React, { useState } from 'react';
import { Navbar } from '@/components/ui/Navbar';
import { PassDetailModal, PassDetail } from '@/components/PassDetailModal';

// Mock data
const recentHistory = [
  {
    id: 1,
    name: 'Trần Minh Quân',
    type: 'Khách đến chơi',
    apartmentCode: 'A2-1508',
    time: '19:05',
    status: 'Đã vào',
    statusColor: 'text-green-600',
    fullData: {
      name: 'Trần Minh Quân',
      type: 'Khách đến chơi',
      apartmentCode: 'A2-1508',
      statusText: 'ĐÃ VÀO THÀNH CÔNG',
      entryTime: '19:05, 28/07/2026',
      approvedBy: 'Bảo vệ Lê B',
      method: 'Quét mã QR',
      phone: '0912 345 678',
      creatorName: 'Nguyễn Thu Hà (Chủ hộ)',
      createdAt: '14:30, 28/07/2026',
      validity: '19:00 - 23:00, 28/07/2026',
    }
  },
  {
    id: 2,
    name: 'Lê Hoàng',
    type: 'Gia sư',
    apartmentCode: 'A2-1508',
    time: '19:20',
    status: 'Đã vào',
    statusColor: 'text-green-600',
    fullData: {
      name: 'Lê Hoàng',
      type: 'Gia sư',
      apartmentCode: 'A2-1508',
      statusText: 'ĐÃ VÀO THÀNH CÔNG',
      entryTime: '19:20, 28/07/2026',
      approvedBy: 'Bảo vệ Lê B',
      method: 'Quét mã QR',
      phone: '0988 123 456',
      creatorName: 'Nguyễn Thu Hà (Chủ hộ)',
      createdAt: '14:45, 28/07/2026',
      validity: '19:00 - 21:00, 28/07/2026',
    }
  }
];

export default function SecurityPage() {
  const [selectedPass, setSelectedPass] = useState<PassDetail | null>(null);

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      <Navbar variant="dark" title="Chốt an ninh" />

      <main className="flex-1 max-w-3xl w-full mx-auto p-6 md:p-8">
        
        {/* Scanner Card */}
        <div className="bg-white rounded-3xl shadow-sm border border-gray-100 p-8 md:p-12 flex flex-col items-center mb-10">
          
          <div className="w-32 h-32 border-2 border-dashed border-blue-400 rounded-2xl flex items-center justify-center mb-6 bg-blue-50/50">
            <svg className="w-10 h-10 text-blue-500" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v1m6 11h2m-6 0h-2v4m0-11v3m0 0h.01M12 12h4.01M16 20h4M4 12h4m12 0h.01M5 8h2a1 1 0 001-1V5a1 1 0 00-1-1H5a1 1 0 00-1 1v2a1 1 0 001 1zm14 0h2a1 1 0 001-1V5a1 1 0 00-1-1h-2a1 1 0 00-1 1v2a1 1 0 001 1zM5 20h2a1 1 0 001-1v-2a1 1 0 00-1-1H5a1 1 0 00-1 1v2a1 1 0 001 1z" />
            </svg>
          </div>

          <h2 className="text-xl font-bold text-slate-900 mb-2">Quét mã QR Khách</h2>
          <p className="text-sm text-slate-500 mb-8 text-center">Hướng camera vào mã QR trên điện thoại khách</p>

          <div className="flex w-full max-w-sm space-x-3">
            <input 
              type="text" 
              placeholder="Hoặc nhập mã (VD: #VK-1234)" 
              className="flex-1 px-4 py-3 rounded-xl border border-gray-200 bg-gray-50/50 text-sm focus:outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 transition-all"
            />
            <button className="bg-blue-600 hover:bg-blue-700 text-white font-medium px-6 py-3 rounded-xl transition-colors shadow-sm active:scale-[0.98]">
              Kiểm tra
            </button>
          </div>
        </div>

        {/* History List */}
        <div>
          <h3 className="text-base font-bold text-slate-900 mb-4">Lịch sử vào gần đây</h3>
          <div className="bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden divide-y divide-gray-100">
            {recentHistory.map((item) => (
              <div 
                key={item.id} 
                className="p-4 md:p-5 flex items-center justify-between hover:bg-gray-50 cursor-pointer transition-colors"
                onClick={() => setSelectedPass(item.fullData)}
              >
                <div className="flex items-center space-x-4">
                  <div className="w-10 h-10 bg-green-50 text-green-500 rounded-full flex items-center justify-center shrink-0">
                    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 16l-4-4m0 0l4-4m-4 4h14m-5 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h7a3 3 0 013 3v1" />
                    </svg>
                  </div>
                  <div>
                    <h4 className="text-sm font-bold text-slate-900">{item.name}</h4>
                    <p className="text-xs text-slate-500 mt-0.5">{item.type} &bull; Căn hộ {item.apartmentCode}</p>
                  </div>
                </div>
                <div className="text-right">
                  <div className="text-sm font-bold text-slate-900">{item.time}</div>
                  <div className={`text-xs font-medium mt-0.5 ${item.statusColor}`}>{item.status}</div>
                </div>
              </div>
            ))}
          </div>
        </div>

      </main>

      {/* Detail Modal */}
      <PassDetailModal 
        isOpen={!!selectedPass} 
        onClose={() => setSelectedPass(null)} 
        data={selectedPass as PassDetail} 
      />

    </div>
  );
}
