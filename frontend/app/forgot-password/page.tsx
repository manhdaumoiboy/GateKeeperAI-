'use client';

import React from 'react';
import Link from 'next/link';

export default function ForgotPasswordPage() {
  return (
    <div className="min-h-screen bg-gray-50 flex items-center justify-center p-4">
      <div className="bg-white rounded-3xl shadow-sm border border-gray-100 w-full max-w-[440px] p-8 md:p-10">
        
        {/* Logo */}
        <div className="flex items-center justify-center space-x-2 mb-10">
          <div className="flex items-center justify-center w-10 h-10 bg-slate-900 text-white rounded-xl font-bold text-xl">
            V
          </div>
          <span className="text-2xl font-bold text-slate-900">VKeeper</span>
        </div>

        {/* Icon */}
        <div className="mb-6">
          <div className="w-12 h-12 bg-blue-50 text-blue-500 rounded-full flex items-center justify-center">
            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 7a2 2 0 012 2m4 0a6 6 0 01-7.743 5.743L11 17H9v2H7v2H4a1 1 0 01-1-1v-2.586a1 1 0 01.293-.707l5.964-5.964A6 6 0 1121 9z" />
            </svg>
          </div>
        </div>

        {/* Header */}
        <div className="mb-8">
          <h1 className="text-2xl font-bold text-slate-900 mb-2">Quên mật khẩu?</h1>
          <p className="text-sm text-slate-500 leading-relaxed">
            Nhập email của bạn và chúng tôi sẽ gửi liên kết đặt lại mật khẩu.
          </p>
        </div>

        {/* Form */}
        <form className="space-y-5" onSubmit={(e) => e.preventDefault()}>
          <div>
            <label className="block text-xs font-bold text-slate-500 uppercase tracking-wide mb-2" htmlFor="email">
              Email
            </label>
            <input 
              id="email"
              type="email" 
              placeholder="Nhập email của bạn" 
              className="w-full px-4 py-3 rounded-xl border border-gray-200 bg-gray-50/50 text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 transition-all text-sm"
              required
            />
          </div>

          <button 
            type="submit"
            className="w-full bg-blue-600 hover:bg-blue-700 text-white font-medium py-3.5 rounded-xl transition-all shadow-sm hover:shadow active:scale-[0.98] mt-2"
          >
            Gửi liên kết
          </button>
        </form>

        {/* Footer */}
        <div className="mt-8 text-center text-sm">
          <Link href="/login" className="font-medium text-slate-500 hover:text-slate-700 flex items-center justify-center space-x-2">
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 19l-7-7m0 0l7-7m-7 7h18" />
            </svg>
            <span>Quay lại đăng nhập</span>
          </Link>
        </div>

      </div>
    </div>
  );
}
