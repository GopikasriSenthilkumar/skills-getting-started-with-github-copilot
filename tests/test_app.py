from copy import deepcopy
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient

import src.app as app_module


@pytest.fixture
def test_activities(monkeypatch):
	activities = deepcopy(app_module.activities)
	monkeypatch.setattr(app_module, "activities", activities)
	return activities


@pytest.fixture
def client(test_activities):
	with TestClient(app_module.app) as test_client:
		yield test_client


def signup_url(activity_name):
	return f"/activities/{quote(activity_name, safe='')}/signup"


def test_get_activities_returns_activity_details(client, test_activities):
	response = client.get("/activities")

	assert response.status_code == 200
	activities = response.json()
	assert activities.keys() == test_activities.keys()
	assert activities["Chess Club"]["participants"] == [
		"michael@mergington.edu",
		"daniel@mergington.edu",
	]


def test_signup_adds_participant(client, test_activities):
	activity_name = "Soccer Team"
	email = "student@mergington.edu"

	response = client.post(signup_url(activity_name), params={"email": email})

	assert response.status_code == 200
	assert response.json() == {
		"message": f"Signed up {email} for {activity_name}"
	}
	assert email in test_activities[activity_name]["participants"]


def test_signup_rejects_duplicate_participant(client, test_activities):
	activity_name = "Chess Club"
	email = test_activities[activity_name]["participants"][0]
	participant_count = len(test_activities[activity_name]["participants"])

	response = client.post(signup_url(activity_name), params={"email": email})

	assert response.status_code == 400
	assert response.json()["detail"] == "Student already signed up for this activity"
	assert len(test_activities[activity_name]["participants"]) == participant_count


def test_signup_rejects_unknown_activity(client):
	response = client.post(
		signup_url("Unknown Activity"),
		params={"email": "student@mergington.edu"},
	)

	assert response.status_code == 404
	assert response.json()["detail"] == "Activity not found"


def test_unregister_removes_participant(client, test_activities):
	activity_name = "Chess Club"
	email = test_activities[activity_name]["participants"][0]

	response = client.delete(signup_url(activity_name), params={"email": email})

	assert response.status_code == 200
	assert response.json() == {
		"message": f"Unregistered {email} from {activity_name}"
	}
	assert email not in test_activities[activity_name]["participants"]


def test_unregister_rejects_unregistered_participant(client):
	response = client.delete(
		signup_url("Soccer Team"),
		params={"email": "not-signed-up@mergington.edu"},
	)

	assert response.status_code == 404
	assert response.json()["detail"] == "Student is not signed up for this activity"


def test_unregister_rejects_unknown_activity(client):
	response = client.delete(
		signup_url("Unknown Activity"),
		params={"email": "student@mergington.edu"},
	)

	assert response.status_code == 404
	assert response.json()["detail"] == "Activity not found"
