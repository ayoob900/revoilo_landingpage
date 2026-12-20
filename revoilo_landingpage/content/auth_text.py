"""Text of the Revoilo sign-in and 404 pages (which replace Frappe's), in Arabic and English."""

from urllib.parse import urlencode

TEXT = {
	"ar": {
		"brand": "ريفويلو",
		"home": "الصفحة الرئيسية",
		"switch": "English",
		"login_title": "تسجيل دخول فريق ريفويلو",
		"login_lead": "للدخول إلى لوحة الإدارة. هل أنت عميل؟",
		"customer_link": "سجّل الدخول إلى مساحة عملك",
		"email": "البريد الإلكتروني",
		"password": "كلمة المرور",
		"show": "إظهار",
		"hide": "إخفاء",
		"sign_in": "تسجيل الدخول",
		"signing_in": "جارٍ تسجيل الدخول…",
		"signed_in": "تم تسجيل الدخول، جارٍ التحويل…",
		"bad_login": "البريد الإلكتروني أو كلمة المرور غير صحيحة.",
		"too_many": "محاولات كثيرة. حاول مرة أخرى بعد قليل.",
		"expired": "انتهت صلاحية كلمة المرور. اطلب من مسؤول النظام تعيين كلمة مرور جديدة.",
		"error": "حدث خطأ. حاول مرة أخرى.",
		"required": "أدخل البريد الإلكتروني وكلمة المرور.",
		"back": "العودة إلى تسجيل الدخول",
		"code_title": "رمز التحقق",
		"code_lead": "أدخل الرمز المكوّن من أرقام لإكمال تسجيل الدخول.",
		"code": "الرمز",
		"verify": "تحقق",
		"code_required": "أدخل الرمز.",
		"bad_code": "الرمز غير صحيح أو انتهت صلاحيته.",
		"code_app": "أدخل الرمز الظاهر في تطبيق المصادقة.",
		"code_sms": "أرسلنا رمز التحقق برسالة نصية إلى جوالك.",
		"code_email": "أرسلنا رمز التحقق إلى بريدك الإلكتروني.",
		"code_not_sent": "تعذّر إرسال رمز التحقق. حاول مرة أخرى أو تواصل مع مسؤول النظام.",
		"code_no_setup": "التحقق بخطوتين غير مُعدّ لحسابك. تواصل مع مسؤول النظام.",
		"code_expired": "انتهت مهلة تسجيل الدخول. سجّل الدخول مرة أخرى.",
		"not_found_title": "الصفحة غير موجودة",
		"not_found_lead": "ربما تغيّر عنوان الصفحة أو لم تعد موجودة.",
		"back_home": "العودة إلى الصفحة الرئيسية",
	},
	"en": {
		"brand": "Revoilo",
		"home": "Home",
		"switch": "العربية",
		"login_title": "Revoilo team sign-in",
		"login_lead": "For the admin area. Are you a customer?",
		"customer_link": "Sign in to your workspace",
		"email": "Email",
		"password": "Password",
		"show": "Show",
		"hide": "Hide",
		"sign_in": "Sign in",
		"signing_in": "Signing in…",
		"signed_in": "Signed in, redirecting…",
		"bad_login": "The email or password is incorrect.",
		"too_many": "Too many attempts. Please try again shortly.",
		"expired": "Your password has expired. Ask an administrator to set a new one.",
		"error": "Something went wrong. Please try again.",
		"required": "Enter your email and password.",
		"back": "Back to sign in",
		"code_title": "Verification code",
		"code_lead": "Enter the code to finish signing in.",
		"code": "Code",
		"verify": "Verify",
		"code_required": "Enter the code.",
		"bad_code": "The code is incorrect or has expired.",
		"code_app": "Enter the code shown in your authenticator app.",
		"code_sms": "We've texted a verification code to your phone.",
		"code_email": "We've emailed you a verification code.",
		"code_not_sent": "We couldn't send the verification code. Try again or contact an administrator.",
		"code_no_setup": "Two-step sign-in isn't set up for your account. Contact an administrator.",
		"code_expired": "Your sign-in timed out. Please sign in again.",
		"not_found_title": "Page not found",
		"not_found_lead": "The address may have changed, or the page no longer exists.",
		"back_home": "Back to home",
	},
}

LOGO = "/assets/revoilo_landingpage/images/logo.png"


def lang_from(args) -> str:
	return "en" if (args or {}).get("lang") == "en" else "ar"


def switch_url(path: str, lang: str, args: dict) -> str:
	"""The same page in the other language, keeping its other query values (such as redirect-to)."""
	query = {k: v for k, v in (args or {}).items() if k != "lang" and v}
	if lang == "ar":
		query["lang"] = "en"
	return path + ("?" + urlencode(query) if query else "")


def page_context(context, path: str, lang: str, args: dict) -> None:
	from revoilo_landingpage import install

	context.update(
		{
			"lang": lang,
			"dir": "rtl" if lang == "ar" else "ltr",
			"t": TEXT[lang],
			"logo": LOGO,
			"favicon": install.FAVICON,
			"home_url": "/" if lang == "ar" else "/en",
			"customer_url": "/sign-in" if lang == "ar" else "/en/sign-in",
			"switch_url": switch_url(path, lang, args),
		}
	)
