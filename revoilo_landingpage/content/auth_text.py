"""Text of the Revoilo sign-in, password and 404 pages (which replace Frappe's), in Arabic and English."""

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
		"forgot_link": "نسيت كلمة المرور؟",
		"sign_in": "تسجيل الدخول",
		"signing_in": "جارٍ تسجيل الدخول…",
		"signed_in": "تم تسجيل الدخول، جارٍ التحويل…",
		"bad_login": "البريد الإلكتروني أو كلمة المرور غير صحيحة.",
		"too_many": "محاولات كثيرة. حاول مرة أخرى بعد قليل.",
		"error": "حدث خطأ. حاول مرة أخرى.",
		"expired": "انتهت صلاحية كلمة المرور. أرسلنا إلى بريدك رابطًا لتعيين كلمة مرور جديدة.",
		"required": "أدخل البريد الإلكتروني وكلمة المرور.",
		"forgot_title": "نسيت كلمة المرور؟",
		"forgot_lead": "أدخل بريدك الإلكتروني وسنرسل لك رابطًا لتعيين كلمة مرور جديدة.",
		"send_link": "أرسل الرابط",
		"sending": "جارٍ الإرسال…",
		"sent": "إذا كان هذا البريد مسجلًا لدينا فقد أرسلنا إليه رابط إعادة التعيين. تحقق من بريدك.",
		"back": "العودة إلى تسجيل الدخول",
		"code_title": "رمز التحقق",
		"code_lead": "أدخل الرمز المكوّن من أرقام لإكمال تسجيل الدخول.",
		"code": "الرمز",
		"verify": "تحقق",
		"code_required": "أدخل الرمز.",
		"bad_code": "الرمز غير صحيح أو انتهت صلاحيته.",
		"set_title": "تعيين كلمة مرور جديدة",
		"change_title": "تغيير كلمة المرور",
		"old_password": "كلمة المرور الحالية",
		"new_password": "كلمة المرور الجديدة",
		"confirm_password": "تأكيد كلمة المرور",
		"password_hint": "8 أحرف على الأقل، وفيها رقم أو رمز.",
		"mismatch": "كلمتا المرور غير متطابقتين.",
		"same_as_old": "كلمة المرور الجديدة مطابقة للحالية.",
		"weak": "كلمة المرور ضعيفة. استخدم 8 أحرف على الأقل مع رقم أو رمز.",
		"save_password": "حفظ كلمة المرور",
		"saving": "جارٍ الحفظ…",
		"password_set": "تم حفظ كلمة المرور الجديدة. جارٍ التحويل…",
		"old_wrong": "كلمة المرور الحالية غير صحيحة.",
		"link_problem": "رابط إعادة التعيين غير صالح أو انتهت صلاحيته أو استُخدم من قبل.",
		"new_link": "اطلب رابطًا جديدًا",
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
		"forgot_link": "Forgot password?",
		"sign_in": "Sign in",
		"signing_in": "Signing in…",
		"signed_in": "Signed in, redirecting…",
		"bad_login": "The email or password is incorrect.",
		"too_many": "Too many attempts. Please try again shortly.",
		"error": "Something went wrong. Please try again.",
		"expired": "Your password has expired. We've emailed you a link to set a new one.",
		"required": "Enter your email and password.",
		"forgot_title": "Forgot your password?",
		"forgot_lead": "Enter your email and we'll send you a link to set a new password.",
		"send_link": "Send link",
		"sending": "Sending…",
		"sent": "If this email is registered with us, we've sent it a reset link. Please check your inbox.",
		"back": "Back to sign in",
		"code_title": "Verification code",
		"code_lead": "Enter the code to finish signing in.",
		"code": "Code",
		"verify": "Verify",
		"code_required": "Enter the code.",
		"bad_code": "The code is incorrect or has expired.",
		"set_title": "Set a new password",
		"change_title": "Change your password",
		"old_password": "Current password",
		"new_password": "New password",
		"confirm_password": "Confirm password",
		"password_hint": "At least 8 characters, with a number or a symbol.",
		"mismatch": "The passwords don't match.",
		"same_as_old": "The new password is the same as the current one.",
		"weak": "This password is too weak. Use at least 8 characters with a number or a symbol.",
		"save_password": "Save password",
		"saving": "Saving…",
		"password_set": "Your new password is saved. Redirecting…",
		"old_wrong": "Your current password is incorrect.",
		"link_problem": "This reset link is invalid, has expired or was already used.",
		"new_link": "Request a new link",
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
