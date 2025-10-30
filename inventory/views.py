from django.shortcuts import render, get_object_or_404, redirect
from .models import Medicine, Sale
from .forms import MedicineForm
from datetime import date
from prophet import Prophet
import pandas as pd
from django.http import HttpResponse
import matplotlib.pyplot as plt
import io, base64
from django.shortcuts import render
from datetime import datetime, timedelta
import json
from django.shortcuts import render, redirect
from .forms import SaleForm
from django.db.models import Sum
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth import login
from .forms import UserRegisterForm
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect



def update_medicine(request, pk):
    # Find the medicine by its primary key (ID)
    medicine = get_object_or_404(Medicine, pk=pk)

    if request.method == "POST":
        # If form is submitted, update the medicine
        form = MedicineForm(request.POST, instance=medicine)
        if form.is_valid():
            form.save()
            return redirect('medicine_list')  # go back to medicine list
    else:
        # If user just opened the page, show the form with current data
        form = MedicineForm(instance=medicine)

    return render(request, 'inventory/update_medicine.html', {'form': form, 'medicine': medicine})

@login_required
def add_medicine(request):
    if request.method == "POST":
        form = MedicineForm(request.POST)
        if form.is_valid():
            medicine = form.save(commit=False)
            medicine.user = request.user  # ✅ link this medicine to the logged-in user
            medicine.save()
            return redirect('medicine_list')
    else:
        form = MedicineForm()
    return render(request, 'inventory/add_medicine.html', {'form': form})


@login_required
def delete_medicine(request, pk):
    medicine = get_object_or_404(Medicine, pk=pk, user=request.user)  # ✅ only delete user’s own medicine
    if request.method == "POST":
        medicine.delete()
        return redirect('medicine_list')
    return render(request, 'inventory/delete_medicine.html', {'medicine': medicine})


@login_required
def medicine_list(request):
    query = request.GET.get('q')
    # ✅ show only the logged-in user’s medicines
    if query:
        medicines = Medicine.objects.filter(user=request.user, name__icontains=query)
    else:
        medicines = Medicine.objects.filter(user=request.user)

    today = date.today()
    alerts = []

    for med in medicines:
        if med.quantity < 10:
            alerts.append(f"⚠ Low stock alert: '{med.name}' has only {med.quantity} units left.")
        days_until_expiry = (med.expiry_date - today).days
        if days_until_expiry <= 7:
            alerts.append(f"⚠ Expiry alert: '{med.name}' will expire in {days_until_expiry} day(s) on {med.expiry_date}.")

    return render(request, 'inventory/medicine_list.html', {
        'medicines': medicines,
        'today': today,
        'alerts': alerts,
    })


def predict_medicine(request, pk):
    medicine = Medicine.objects.get(pk=pk)

    # Start from today's date
    today = date.today()

    # Simulated historical data
    data = {
        "ds": pd.date_range(start=today - timedelta(days=10), periods=10, freq="D"),
        "y": [medicine.quantity - i*2 for i in range(10)]
    }
    df = pd.DataFrame(data)

    # Train Prophet model
    model = Prophet()
    model.fit(df)

    # Forecast next 30 days
    future = model.make_future_dataframe(periods=30)
    forecast = model.predict(future)

    # Find stockout day
    stockout_day = None
    for _, row in forecast.iterrows():
        if row["yhat"] <= 0:
            stockout_day = row["ds"].date()
            break

    # Create chart
    fig = model.plot(forecast)

    # Add stockout marker
    if stockout_day:
        plt.axvline(stockout_day, color="red", linestyle="--", linewidth=2, label="Stockout Day")
        plt.legend()

    # Save chart
    buf = io.BytesIO()
    plt.savefig(buf, format="png")
    buf.seek(0)
    img_base64 = base64.b64encode(buf.read()).decode("utf-8")
    plt.close(fig)

    # Render template
    return render(request, "inventory/predict_medicine.html", {
        "medicine": medicine,
        "chart": img_base64,
        "stockout_day": stockout_day,
    })



# Dummy prediction functions (replace with your real ones)
def predict_stockout(med):
    # Example logic: Assume stock runs out in (quantity / 5) days
    if med.quantity > 0:
        return datetime.today().date() + timedelta(days=med.quantity // 5)
    return None

def predict_demand(med):
    # Example logic: Demand increases by 20%
    return int(med.quantity * 1.2)

def calculate_reorder(med):
    # Example logic: If quantity < 50, recommend reorder
    return max(0, 100 - med.quantity)


def distributor_dashboard(request):
    today = datetime.today().date()
    predictions = []

    # 🔁 Build prediction list for all medicines
    for med in Medicine.objects.all():
        stockout_day = predict_stockout(med)
        predicted_next_month = predict_demand(med)
        reorder_quantity = calculate_reorder(med)

        alerts = []
        if stockout_day and stockout_day <= today + timedelta(days=7):
            alerts.append("⚠️ Stockout likely within a week")
        if med.expiry_date and med.expiry_date <= today + timedelta(days=30):
            alerts.append("🩺 Expiring soon")
        if reorder_quantity > 0:
            alerts.append(f"📦 Reorder at least {reorder_quantity} units")

        predictions.append({
            "medicine": med,
            "stockout_day": stockout_day,
            "predicted_next_month": predicted_next_month,
            "reorder_quantity": reorder_quantity,
            "alerts": alerts
        })

    # 📊 Create a dataframe of medicines with stockout days
    df = pd.DataFrame([
        {
            "name": p["medicine"].name,
            "stockout_day": p["stockout_day"]
        }
        for p in predictions if p["stockout_day"] is not None
    ])

    # ✅ Handle case where no stockout predictions exist
    if df.empty:
        top5_names = []
        top5_days = []
    else:
        df = df.sort_values(by="stockout_day").head(5)
        top5_names = df["name"].tolist()
        top5_days = [(d - today).days for d in df["stockout_day"]]

    return render(request, "inventory/distributor_dashboard.html", {
        "predictions": predictions,
        "today": today,
        "top5_names": top5_names,
        "top5_days": top5_days
    })

def enter_sales(request):
    if request.method == 'POST':
        form = SaleForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('enter_sales')  # refresh page after submission
    else:
        form = SaleForm()
    recent_sales = Sale.objects.order_by('-date')[:10]  # last 10 sales
    return render(request, 'inventory/enter_sales.html', {
        'form': form,
        'recent_sales': recent_sales
    })

def predict_sales(request):
    # 1️⃣ Get all sales data
    sales = Sale.objects.all().select_related('medicine')

    if not sales.exists():
        return render(request, "inventory/predict_sales.html", {
            "error": "No sales data available yet."
        })

    # 2️⃣ Convert sales to a pandas DataFrame for easier prediction
    data = []
    for s in sales:
        data.append({
            "medicine": s.medicine.name,
            "quantity_sold": s.quantity_sold,
            "date": s.date
        })

    df = pd.DataFrame(data)

    # 3️⃣ Group by medicine and date
    df_grouped = df.groupby(["medicine", "date"])["quantity_sold"].sum().reset_index()

    # 4️⃣ Calculate daily average sales for each medicine
    avg_sales = df_grouped.groupby("medicine")["quantity_sold"].mean()

    # 5️⃣ Predict sales for next 30 days
    predictions = []
    for medicine, avg in avg_sales.items():
        total_predicted = avg * 30
        med_obj = Medicine.objects.get(name=medicine)
        predictions.append({
            "medicine": medicine,
            "predicted_30_days": round(total_predicted),
            "current_stock": med_obj.quantity,
            "will_run_out": "⚠️ YES" if total_predicted > med_obj.quantity else "✅ NO"
        })

    # 6️⃣ Convert prediction results to a list for template
    predictions_sorted = sorted(predictions, key=lambda x: x["predicted_30_days"], reverse=True)

    return render(request, "inventory/predict_sales.html", {
        "predictions": predictions_sorted
    })


def restock_recommendations(request):
    from .models import Medicine, Sale
    import pandas as pd

    # 1️⃣ Get all sales data
    sales = Sale.objects.all().select_related('medicine')

    if not sales.exists():
        return render(request, "inventory/restock_recommendations.html", {
            "error": "No sales data available yet."
        })

    # 2️⃣ Convert sales to pandas DataFrame
    data = []
    for s in sales:
        data.append({
            "medicine": s.medicine.name,
            "quantity_sold": s.quantity_sold,
            "date": s.date
        })

    df = pd.DataFrame(data)
    df_grouped = df.groupby(["medicine", "date"])["quantity_sold"].sum().reset_index()
    avg_sales = df_grouped.groupby("medicine")["quantity_sold"].mean()

    # 3️⃣ Predict next 30 days
    recommendations = []
    for medicine, avg in avg_sales.items():
        predicted = avg * 30
        med_obj = Medicine.objects.get(name=medicine)
        restock_needed = max(predicted - med_obj.quantity, 0)

        # Urgency logic
        if restock_needed == 0:
            urgency = "Low"
            color = "green"
        elif restock_needed < 100:
            urgency = "Medium"
            color = "orange"
        else:
            urgency = "High"
            color = "red"

        stock_percentage = (med_obj.quantity / predicted) * 100 if predicted > 0 else 0

        recommendations.append({
            "medicine": medicine,
            "predicted_sales": round(predicted),
            "current_stock": med_obj.quantity,
            "restock_needed": round(restock_needed),
            "urgency": urgency,
            "color": color,
            "stock_percentage": round(stock_percentage)
        })


    return render(request, "inventory/restock_recommendations.html", {
        "recommendations": recommendations
    })


def signup_view(request):
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('medicine_list')  # or wherever you want after signup
    else:
        form = UserRegisterForm()
    return render(request, 'inventory/signup.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                return redirect('medicine_list')  # go to homepage after login
    else:
        form = AuthenticationForm()
    return render(request, 'inventory/login.html', {'form': form})

def logout_view(request):
    logout(request)
    return redirect('login')



'''def add_medicine(request):
    if request.method == "POST":
        form = MedicineForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('medicine_list')  # back to list page
    else:
        form = MedicineForm()
    return render(request, 'inventory/add_medicine.html', {'form': form})

def delete_medicine(request, pk):
    medicine = get_object_or_404(Medicine, pk=pk)
    if request.method == "POST":
        medicine.delete()
        return redirect('medicine_list')
    return render(request, 'inventory/delete_medicine.html', {'medicine': medicine})


def medicine_list(request):
    query = request.GET.get('q')
    if query:
        medicines = Medicine.objects.filter(name__icontains=query)
    else:
        medicines = Medicine.objects.all()

    today = date.today()

    # Prepare notifications
    alerts = []
    for med in medicines:
        if med.quantity < 10:
            alerts.append(f"⚠ Low stock alert: '{med.name}' has only {med.quantity} units left.")

        days_until_expiry = (med.expiry_date - today).days
        if days_until_expiry <= 7:
            alerts.append(f"⚠ Expiry alert: '{med.name}' will expire in {days_until_expiry} day(s) on {med.expiry_date}.")

    return render(request, 'inventory/medicine_list.html', {
        'medicines': medicines,
        'today': today,
        'alerts': alerts,
    })
'''