from flask import Flask, jsonify, request
from validators import check_date, check_whole_number, check_string_emptyfield, check_whole_non_negative_number, check_non_negative_number, check_positive_number
from sqlalchemy import select, func
from database import SessionLocal
from models import Workout, Meal, Bodyweight, User
from datetime import datetime, timedelta, date, timezone
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash,  check_password_hash
import os
from dotenv import load_dotenv
import jwt

load_dotenv()

secret_key = os.getenv("SECRET_KEY")

def get_current_user_id():
    header = request.headers.get("Authorization")
    if header is None or not header.startswith("Bearer "):
        return None
    token = header.split(" ")[1]
    try:
        data = jwt.decode(token, secret_key, algorithms=["HS256"])
    except jwt.InvalidTokenError:
        return None
    return int(data["sub"])


#making the webserver flask app in a variable
app = Flask(__name__) 

#making route
@app.route('/') #this is decorator/ / surfing to this function should start
def home():
    return "Hello World" #sends text back to browser, visitor sees this on his screen

#route2
@app.route('/hello')
def hello():
    return "GOOD DAY, how are you?"

#route3
@app.route('/test-workout')
def test_workout():
    workout = {"exercise": "pullup",
               "sets": 4,
               "reps": 10,
               "weight": 50}
    return jsonify(workout)

#view workouts route and adding a workout
@app.route('/api/workouts', methods=['GET'])
def api_get_workouts():
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify("Unauthorized"), 401

    with SessionLocal() as session:
        stmt = select(Workout).order_by(Workout.id).where(Workout.user_id == user_id)
        workouts = session.scalars(stmt).all()
        result = [workout.to_dict() for workout in workouts]
    return jsonify(result)

@app.route('/api/workouts', methods=['POST'])
def api_add_workout():
        user_id = get_current_user_id()
        if user_id is None:
            return jsonify("Unauthorized"), 401

        data = request.get_json(silent=True) #vang json data op

        #bestaat de data en of json object dict is
        if data is None or type(data) is not dict:
            return jsonify("No valid data"), 400
        
        #controleren of de velden bestaan
        verplichte_velden = ["date", "exercise", "sets", "reps", "weight"]
        for veld in verplichte_velden:
            if veld not in data:
                return jsonify({"error": f"Missing required field: {veld}"}), 400

        #validatie validators
        error = (check_date(data["date"]) or
                 check_string_emptyfield(data["exercise"]) or
                 check_whole_number(data["sets"]) or
                 check_whole_number(data["reps"]) or
                 check_non_negative_number(data["weight"])
        )

        if error:
            return jsonify(error), 400

        day = datetime.strptime(data["date"], "%d-%m-%Y").date()

        with SessionLocal() as session:
            new_workout = Workout(date=day,
                                  exercise=data["exercise"],
                                  sets=data["sets"],
                                  reps=data["reps"],
                                  weight=data["weight"],
                                  user_id=user_id)
            session.add(new_workout)
            session.commit()
            return jsonify("Workout Added!"), 201


#view one workout route, delete and update
@app.route("/api/workouts/<int:id>", methods=['GET'])
def api_one_workout(id):
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify("Unauthorized"), 401
    
    with SessionLocal() as session:
        workout = session.get(Workout, id)
        if workout is None or workout.user_id != user_id:
            return jsonify("Error! Workout not found."), 404
        else:
            return jsonify(workout.to_dict()), 200
    
@app.route("/api/workouts/<int:id>", methods=['DELETE'])
def api_delete_workout(id):
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify("Unauthorized"), 401
    
    with SessionLocal() as session:
        workout = session.get(Workout, id)
        if workout is None or workout.user_id != user_id:
            return jsonify("Workout does not exist!"), 404

        session.delete(workout)
        session.commit()
        return jsonify("Workout Deleted!"), 200

@app.route("/api/workouts/<int:id>", methods=['PUT'])
def api_update_workout(id):
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify("Unauthorized"), 401

    #step 1: get json data
    data = request.get_json(silent=True)

    #step 2: controlling if json exist or is a dict
    if data is None or type(data) is not dict:
        return jsonify("No valid data"), 400

    #step 3: controlling if field exists
    whitelist = ["date", "exercise", "sets", "reps", "weight"]

    field = data.get("field")
    new_value = data.get("new_value")

    if field not in whitelist:
        return jsonify("Error, bad request!"), 400

    #step 4: controlling new_value validation as the right type for that field
    value_to_set = new_value
    error = None
    if field == "date":
        error = check_date(value_to_set)
        if error is None:
            value_to_set = datetime.strptime(new_value, "%d-%m-%Y").date()

    elif field == "exercise":
        error = check_string_emptyfield(new_value)
        
    elif field == "sets":
        error = check_whole_number(new_value)

    elif field == "reps":
        error = check_whole_number(new_value)

    elif field == "weight":
        error = check_non_negative_number(new_value)

    if error:
        return jsonify(error), 400

    

    #zoek de workout en pass aan met setattr()
    with SessionLocal() as session:
        workout = session.get(Workout, id)
        if workout is None or workout.user_id != user_id:
            return jsonify("Workout does not exist!"), 404

        setattr(workout, field, value_to_set)
        session.commit()
        return jsonify("Workout Updated!"), 200

    
#view meals
@app.route('/api/meals', methods=['GET'])
def api_meals():
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify("Unauthorized"), 401
    
    with SessionLocal() as session:
        stmt = select(Meal).order_by(Meal.id).where(Meal.user_id == user_id)
        meals = session.scalars(stmt).all()
        result = [meal.to_dict() for meal in meals]
        return jsonify(result)

#add meal
@app.route('/api/meals', methods=['POST'])
def api_add_meal():
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify("Unauthorized"), 401
    
    data = request.get_json(silent=True)

    #bestaat data en is json een dict?
    if data is None or type(data) is not dict:
        return jsonify("No valid data"), 400

    #do the fields exist?
    field = ["date", "name", "calories", "protein", "carbs", "fats"]
    for f in field:
        if f not in data:
            return jsonify(f"Error, missing required field: {f}"), 400

    #controlling right user input - validation input
    error = (check_date(data["date"]) or
                 check_string_emptyfield(data["name"]) or
                 check_whole_number(data["calories"]) or
                 check_whole_non_negative_number(data["protein"]) or 
                 check_whole_non_negative_number(data["carbs"]) or
                 check_whole_non_negative_number(data["fats"]))

    if error:
        return jsonify(error), 400

    day = datetime.strptime(data["date"], "%d-%m-%Y").date()

    with SessionLocal() as session:
        new_meal = Meal(date=day,
                        name=data["name"],
                        calories=data["calories"],
                        protein=data["protein"],
                        carbs=data["carbs"],
                        fats=data["fats"],
                        user_id=user_id)
        session.add(new_meal)
        session.commit()
        return jsonify("Meal Added!"), 201
        
        

#Route view one meal
@app.route("/api/meals/<int:id>", methods=['GET'])
def api_one_meal(id):
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify("Unauthorized"), 401
    
    with SessionLocal() as session:
        meal = session.get(Meal, id)
        if meal is None or meal.user_id != user_id:
            return jsonify("Meal does not exist!"), 404
        else:
            return jsonify(meal.to_dict()), 200

#Route delete meal
@app.route("/api/meals/<int:id>", methods=['DELETE'])
def api_delete_meal(id):
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify("Unauthorized"), 401
    
    with SessionLocal() as session:
        meal = session.get(Meal, id)
        if meal is None or meal.user_id != user_id:
            return jsonify("Meal does not exist!"), 404

        session.delete(meal)
        session.commit()
        return jsonify("Meal Deleted!"), 200

#Route update meal
@app.route("/api/meals/<int:id>", methods=['PUT'])
def api_update_meal(id):
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify("Unauthorized"), 401

    #get json data step 1
    data = request.get_json(silent=True)

    #control of json exist or dict step 2
    if data is None or type(data) is not dict:
        return jsonify("No valid data"), 400

    #make whitelist + get field and new_value from the data
    whitelist = ["date", "name", "calories", "protein", "carbs", "fats"]
    field = data.get("field")
    new_value = data.get("new_value")

    #control if field in whitelist
    if field not in whitelist:
        return jsonify("Error, bad request!"), 400

    #validation input new_value
    value_to_set = new_value
    error = None    #empty box 

    if field == "date":
        error = check_date(value_to_set)
        if error is None:
            value_to_set = datetime.strptime(new_value, "%d-%m-%Y").date()
    elif field == "name":
        error = check_string_emptyfield(new_value)
    elif field == "calories":
        error = check_whole_number(new_value)
    elif field == "protein":
        error = check_whole_non_negative_number(new_value)
    elif field == "carbs":
        error = check_whole_non_negative_number(new_value)
    elif field == "fats":
        error = check_whole_non_negative_number(new_value)

    if error:
        return jsonify(error), 400

    #zoek de maaltijd en pass aan met setattr()
    with SessionLocal() as session:
        meal = session.get(Meal, id)
        if meal is None or meal.user_id != user_id:
            return jsonify("Meal does not exist!"), 404

        setattr(meal, field, value_to_set)
        session.commit()
        return jsonify("Meal Updated!"), 200

#view bodyweight
@app.route('/api/body-weight', methods=['GET'])
def api_view_bodyweights():
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify("Unauthorized"), 401
    
    with SessionLocal() as session:
        stmt = select(Bodyweight).order_by(Bodyweight.the_date).where(Bodyweight.user_id == user_id)
        bodyweights = session.scalars(stmt).all()
        result = [b.to_dict() for b in bodyweights]
        return jsonify(result)

@app.route('/api/body-weight/<int:id>', methods=['GET'])
def api_one_bodyweight(id):
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify("Unauthorized"), 401
    
    with SessionLocal() as session:
        bodyweight = session.get(Bodyweight, id)
        if bodyweight is None or bodyweight.user_id != user_id:
            return jsonify("Bodyweight does not exist!"), 404
        return jsonify(bodyweight.to_dict()), 200

#add bodyweight                          
#URL en toegestane methode(post)
@app.route('/api/body-weight', methods=['POST'])
def api_add_bodyweight():
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify("Unauthorized"), 401
    
    #json ophalen
    data = request.get_json(silent=True)
    #controleren of het dictionary is
    if data is None or type(data) is not dict:
        return jsonify("No valid data!"), 400
    #valideren met helpers en bij fout een 400 terug geven
    for veld in ["date", "weight"]:
        if veld not in data:
            return jsonify(f"Missing required field: {veld}"), 400

    error = (check_date(data["date"]) or check_positive_number(data["weight"]))

    if error:
        return jsonify(error), 400
    
    #de datum tekst omzetten naar echt datumobject
    day = datetime.strptime(data["date"], "%d-%m-%Y").date()

    #een sessie openen, een bodyweight maken met vaste current_user_id, toevoegen en committen
    with SessionLocal() as session:
        new_weight = Bodyweight(the_date=day,
                                weight=data["weight"],
                                user_id=user_id)
        session.add(new_weight)
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
            return jsonify("A weight for this date already exists"), 409
        return jsonify("Bodyweight Added!"), 201

    #een bericht met 201 teruggeven

#delete bodyweight
@app.route('/api/body-weight/<int:id>', methods=['DELETE'])
def api_delete_bodyweight(id):
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify("Unauthorized"), 401
    
    with SessionLocal() as session:
        bodyweight = session.get(Bodyweight, id)
        if bodyweight is None or bodyweight.user_id != user_id:
            return jsonify("Bodyweight does not exist!"), 404
        session.delete(bodyweight)
        session.commit()
        return jsonify("Bodyweight Deleted!"), 200

#update bodyweight
@app.route('/api/body-weight/<int:id>', methods=['PUT'])
def api_update_bodyweight(id):
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify("Unauthorized"), 401
    
    data = request.get_json(silent=True)

    if data is None or type(data) is not dict:
        return jsonify("No valid data!"), 400

    weight = "weight"
    if weight not in data:
        return jsonify("Required veld does not exist!"), 400

    error = check_positive_number(data["weight"])
    if error:
        return jsonify(error), 400

    with SessionLocal() as session:
        bodyweight = session.get(Bodyweight, id)
        if bodyweight is None or bodyweight.user_id != user_id:
            return jsonify("Bodyweight does not exist!"), 404
        bodyweight.weight = data["weight"]
        session.commit()
        return jsonify("Bodyweight Updated!"), 200

# route GET /api/stats/calories
@app.route('/api/stats/calories', methods=['GET'])
def api_total_calories():
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify("Unauthorized"), 401
    # datum uit de URL lezen
    day = request.args.get("date")
    # controleren of de datum bestaat en geldig is, anders 400
    error = check_date(day)
    if error:
        return jsonify(error), 400

    day_date = datetime.strptime(day, "%d-%m-%Y").date()

    # sessie openen
    with SessionLocal() as session:
        stmt = select(func.coalesce(func.sum(Meal.calories), 0)).where(Meal.date == day_date).where(Meal.user_id == user_id)
        # de som van de calorieën voor die datum ophalen
        total = session.scalar(stmt)
    # JSON teruggeven met de datum en het totaal
    return jsonify({"date": day, "calories": total})

# route GET /api/stats/weight/average
@app.route('/api/stats/weight/average', methods=['GET'])
def api_weight_average():
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify("Unauthorized"), 401
    
    day = request.args.get("date")
    if day is None:
        base = date.today()
    else:
        error = check_date(day)
        if error:
            return jsonify(error), 400
        base = datetime.strptime(day, "%d-%m-%Y").date()

    start = base - timedelta(days=base.weekday())
    end = start + timedelta(days=6)
    prev_start = start - timedelta(days=7)
    prev_end = end - timedelta(days=7)
    #query
    with SessionLocal() as session:
        stmt = select(func.avg(Bodyweight.weight)).where(
            Bodyweight.user_id == user_id,
            Bodyweight.the_date >= start,
            Bodyweight.the_date <= end
        )
        average = session.scalar(stmt)

        stmt_prev = select(func.avg(Bodyweight.weight)).where(
            Bodyweight.user_id == user_id,
            Bodyweight.the_date >= prev_start,
            Bodyweight.the_date <= prev_end
        )

        previous = session.scalar(stmt_prev)

    if average is not None:
        average = float(round(average, 1))
    if previous is not None:
        previous = float(round(previous, 1))

    if average is None or previous is None:
        trend = None
    else:
        trend = round(average - previous, 1)

    return jsonify({
        "start": start.strftime("%d-%m-%Y"),
        "end": end.strftime("%d-%m-%Y"),
        "average": average,
        "previous_average": previous,
        "trend": trend
    }), 200

# vooruitgang per oefening
@app.route('/api/stats/exercise-progress', methods=['GET'])
def api_exercise_progress():
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify("Unauthorized"), 401
    
    exercise = request.args.get("exercise")

    error = check_string_emptyfield(exercise)
    if error:
        return jsonify(error), 400

    with SessionLocal() as session:
        stmt = (select(Workout.date, func.max(Workout.weight))
                .where(Workout.exercise == exercise, Workout.user_id == user_id)
                .group_by(Workout.date)
                .order_by(Workout.date))
        rows = session.execute(stmt).all()

    first = None
    if rows:
        first = float(rows[0][1])

    progress = []
    for the_date, weight in rows:
        weight = float(weight)
        if first == 0:
            change = None
        else: 
            change = round((weight - first) / first * 100, 1)
        progress.append({"date": the_date.strftime("%d-%m-%Y"),
                         "weight": weight,
                         "change_pct": change})
    return jsonify({"exercise": exercise, "progress": progress}), 200

@app.route('/api/register', methods=['POST'])
def api_register():
    data = request.get_json(silent=True)
    if data is None or type(data) is not dict:
            return jsonify("No valid data!"), 400
    username = data.get("username")
    password = data.get("password")

    #controleren leeg? te kort? dan 400 foutcode
    error = check_string_emptyfield(username) or check_string_emptyfield(password)
    if error:
        return jsonify(error), 400
    if len(password) < 8:
        return jsonify("Wachtwoord minimaal 8 tekens"), 400

    with SessionLocal() as session:
        #bestaat deze gebruiker al controle? 409 foutmelding
        bestaand = session.scalar(select(User).where(User.username == username))
        if bestaand:
            return jsonify("gebruikersnaam bestaat al"), 409

        #wachtwoord omzetten naar een hash en pas dan opslaan
        user = User(username=username, password_hash=generate_password_hash(password))
        session.add(user)
        session.commit()
        return jsonify({"id": user.id, "username": user.username}), 201

@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.get_json(silent=True)
    if data is None or type(data) is not dict:
        return jsonify("No valid data!"), 400
    username = data.get("username")
    password = data.get("password")

    error = check_string_emptyfield(username) or check_string_emptyfield(password)
    if error:
        return jsonify(error), 400

    with SessionLocal() as session:
        user = session.scalar(select(User).where(User.username == username))

        # drie gevallen, dezelfde melding: geen gebruiker, geen hash, fout wachtwoord
        if user is None or user.password_hash is None or not check_password_hash(user.password_hash, password):
            return jsonify("Invalid username or password"), 401

        token = jwt.encode(
            {"sub": str(user.id), "exp": datetime.now(timezone.utc) + timedelta(hours=1)},
            secret_key,
            algorithm="HS256",
        )
    return jsonify({"token": token}), 200
#making sure the app can start
if __name__ == "__main__":
    app.run(debug=True) #debug=True makes that server restarts automatic when something changes in code
