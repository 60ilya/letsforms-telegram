from aiogram import Router, Dispatcher

def setup_handlers(dp: Dispatcher):
    from .start import router as start_router
    from .forms.router import router as forms_router
    from .common import router as common_router
    
    dp.include_router(start_router)
    dp.include_router(forms_router)
    dp.include_router(common_router)