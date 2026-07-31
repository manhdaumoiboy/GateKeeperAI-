'use client';

import React from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';

interface NavbarProps {
  variant?: 'dark' | 'light';
  title: string;
  showBackButton?: boolean;
}

export function Navbar({ variant = 'dark', title, showBackButton = false }: NavbarProps) {
  const router = useRouter();
  
  if (variant === 'light') {
    return (
      <nav className="flex items-center justify-between px-6 py-4 bg-white border-b border-gray-200">
        <div className="flex-1">
          {showBackButton && (
            <button 
              onClick={() => router.back()}
              className="flex items-center space-x-2 text-sm font-medium text-slate-600 hover:text-slate-900"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 19l-7-7m0 0l7-7m-7 7h18" />
              </svg>
              <span>Quay lại</span>
            </button>
          )}
        </div>
        
        <div className="flex-1 text-center">
          <h1 className="text-base font-bold text-slate-900">{title}</h1>
        </div>
        
        <div className="flex-1"></div>
      </nav>
    );
  }

  // Dark variant (Security page)
  return (
    <nav className="flex items-center justify-between px-6 py-4 bg-[#1a1f2e] text-white">
      {/* Left */}
      <div className="flex items-center space-x-3">
        <div className="flex items-center space-x-1.5">
          <div className="flex items-center justify-center w-6 h-6 bg-white text-[#1a1f2e] rounded font-bold text-xs">
            V
          </div>
          <span className="font-bold tracking-tight">VKeeper</span>
        </div>
        <div className="h-4 w-px bg-slate-700"></div>
        <span className="text-sm font-medium">{title}</span>
      </div>

      {/* Right */}
      <div className="flex items-center space-x-6 text-sm text-slate-300">
        <Link href="/profile" className="flex items-center space-x-2 hover:text-white transition-colors">
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
          </svg>
          <span>Cá nhân</span>
        </Link>
        
        <div className="flex items-center space-x-2">
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3.055 11H5a2 2 0 012 2v1a2 2 0 002 2 2 2 0 012 2v2.945M8 3.935V5.5A2.5 2.5 0 0010.5 8h.5a2 2 0 012 2 2 2 0 104 0 2 2 0 012-2h1.064M15 20.488V18a2 2 0 012-2h3.064M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          <span>VI</span>
        </div>

        <button className="flex items-center space-x-2 text-red-400 hover:text-red-300 transition-colors">
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
          </svg>
          <span>Đăng xuất</span>
        </button>
      </div>
    </nav>
  );
}
