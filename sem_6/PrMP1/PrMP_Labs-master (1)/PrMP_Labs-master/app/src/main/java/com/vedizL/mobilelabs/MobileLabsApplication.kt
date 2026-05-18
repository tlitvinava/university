package com.tlitv.mobilelabs

import android.app.Application
import com.tlitv.mobilelabs.data.auth.AuthManager

class MobileLabsApplication : Application() {
    override fun onCreate() {
        super.onCreate()
        AuthManager.init(this)
    }
}