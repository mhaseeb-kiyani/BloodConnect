
// ===============================
// PASSWORD VISIBILITY
// ===============================

function setupPasswordToggles() {

    const toggleButtons = document.querySelectorAll("[data-password-target]");

    toggleButtons.forEach(function(button) {

        button.addEventListener("click", function() {

            const input = document.getElementById(
                button.dataset.passwordTarget
            );

            if (!input) return;

            const isHidden = input.type === "password";
            input.type = isHidden ? "text" : "password";
            button.classList.toggle("is-visible", isHidden);

            const label = isHidden ? "Hide password" : "Show password";
            button.setAttribute("aria-label", label);
            button.setAttribute("title", label);

        });

    });

}


// ===============================
// PASSWORD CHECKLIST
// ===============================

function getPasswordRules(password) {

    return {
        length: password.length >= 8,
        uppercase: /[A-Z]/.test(password),
        lowercase: /[a-z]/.test(password),
        number: /\d/.test(password),
        special: /[^A-Za-z0-9]/.test(password)
    };

}

function updatePasswordChecklist(password) {

    const rules = getPasswordRules(password);

    Object.keys(rules).forEach(function(ruleName) {

        const ruleElement = document.querySelector(
            '[data-password-rule="' + ruleName + '"]'
        );

        if (ruleElement) {
            ruleElement.classList.toggle("valid", rules[ruleName]);
        }

    });

}

function setupPasswordChecklist() {

    const passwordInput = document.getElementById("password");

    if (!passwordInput) return;

    updatePasswordChecklist("");

    passwordInput.addEventListener("input", function() {
        updatePasswordChecklist(passwordInput.value);
    });

}

function passwordMeetsRequirements(password) {

    const rules = getPasswordRules(password);

    return Object.values(rules).every(function(isValid) {
        return isValid;
    });

}


// ===============================
// REGISTRATION VALIDATION
// ===============================

function showValidationPopup(message) {

    const popup = document.getElementById("validationPopup");
    const messageElement = document.getElementById("validationMessage");

    if (!popup || !messageElement) return;

    messageElement.textContent = message;
    popup.classList.add("show");

}

function closeValidationPopup() {

    const popup = document.getElementById("validationPopup");

    if (popup) {
        popup.classList.remove("show");
    }

}

function validateRegistrationForm() {

    const name = document.getElementById("name").value.trim();
    const email = document.getElementById("email").value.trim();
    const password = document.getElementById("password").value;
    const phone = document.getElementById("phone").value.trim();
    const bloodGroup = document.getElementById("blood_group").value;
    const city = document.getElementById("city").value.trim();

    if (!name || !email || !password || !phone || !bloodGroup || !city) {
        showValidationPopup("Please fill in all registration fields.");
        return false;
    }

    const emailPattern = /^[A-Za-z0-9._%+-]+@gmail\.com$/;

    if (!emailPattern.test(email)) {
        showValidationPopup("Enter a valid Gmail address ending with @gmail.com.");
        return false;
    }

    const phonePattern = /^03\d{9}$/;

    if (!phonePattern.test(phone)) {
        showValidationPopup("Phone number must be 11 digits and start with 03.");
        return false;
    }

    if (!passwordMeetsRequirements(password)) {
        showValidationPopup(
            "Please complete all password requirements shown below the password field."
        );
        return false;
    }

    return true;

}


// ===============================
// DATABASE DONOR DATA
// ===============================

const donorDataElement = document.getElementById("donor-data");
let donors = donorDataElement
    ? JSON.parse(donorDataElement.dataset.donors)
    : [];


// ===============================
// DISPLAY DONORS
// ===============================

function renderDonors() {

    const tableBody = document.getElementById("donorTableBody");

    if (!tableBody) return;

    tableBody.innerHTML = "";

    const searchInput = document.getElementById("donorSearch");

    const searchValue = searchInput
        ? searchInput.value.toLowerCase().trim()
        : "";

    const filteredDonors = donors.filter(function(donor) {

        return (
            donor.name.toLowerCase().includes(searchValue) ||
            donor.blood.toLowerCase().includes(searchValue) ||
            donor.city.toLowerCase().includes(searchValue)
        );

    });

    filteredDonors.forEach(function(donor) {

        const row = document.createElement("tr");

        const nameCell = document.createElement("td");
        nameCell.textContent = donor.name;

        const bloodCell = document.createElement("td");
        bloodCell.textContent = donor.blood;

        const cityCell = document.createElement("td");
        cityCell.textContent = donor.city;

        const phoneCell = document.createElement("td");
        phoneCell.textContent = donor.phone;

        const availabilityCell = document.createElement("td");

        const availabilitySelect = document.createElement("select");
        availabilitySelect.className = "availability-select";

        ["Available", "Unavailable"].forEach(function(status) {

            const option = document.createElement("option");
            option.value = status;
            option.textContent = status;

            if (donor.availability === status) {
                option.selected = true;
            }

            availabilitySelect.appendChild(option);

        });

        availabilitySelect.addEventListener("change", function() {

            const formData = new URLSearchParams();
            formData.append("availability", availabilitySelect.value);

            fetch("/admin/donor/" + donor.id + "/availability", {
                method: "POST",
                body: formData
            }).then(function() {
                window.location.reload();
            });

        });

        availabilityCell.appendChild(availabilitySelect);

        const actionCell = document.createElement("td");

        const editButton = document.createElement("button");
        editButton.textContent = "Edit";
        editButton.className = "edit-btn";

        editButton.addEventListener("click", function() {
            editDonor(donor.id);
        });

        const deleteButton = document.createElement("button");
        deleteButton.textContent = "Delete";
        deleteButton.className = "delete-btn";

        deleteButton.addEventListener("click", function() {
            deleteDonor(donor.id);
        });

        actionCell.appendChild(editButton);
        actionCell.appendChild(deleteButton);

        row.appendChild(nameCell);
        row.appendChild(bloodCell);
        row.appendChild(cityCell);
        row.appendChild(phoneCell);
        row.appendChild(availabilityCell);
        row.appendChild(actionCell);

        tableBody.appendChild(row);

    });

    updateStatistics();

}


// ===============================
// UPDATE STATISTICS
// ===============================

function updateStatistics() {

    const total = donors.length;

    const available = donors.filter(function(donor) {
        return donor.availability === "Available";
    }).length;

    const unavailable = donors.filter(function(donor) {
        return donor.availability === "Unavailable";
    }).length;

    const totalElement = document.getElementById("totalDonors");
    const availableElement = document.getElementById("availableDonors");
    const unavailableElement = document.getElementById("unavailableDonors");

    if (totalElement) totalElement.textContent = total;
    if (availableElement) availableElement.textContent = available;
    if (unavailableElement) unavailableElement.textContent = unavailable;

}


// ===============================
// CLOSE DONOR FORM
// ===============================

function closeDonorForm() {

    const modal = document.getElementById("donorModal");

    if (modal) {
        modal.classList.remove("show");
    }

}


// ===============================
// EDIT DONOR
// ===============================

function editDonor(id) {

    const donor = donors.find(function(item) {
        return item.id === id;
    });

    if (!donor) return;

    document.getElementById("donorId").value = donor.id;
    document.getElementById("donorName").value = donor.name;
    document.getElementById("donorBlood").value = donor.blood;
    document.getElementById("donorCity").value = donor.city;
    document.getElementById("donorPhone").value = donor.phone;
    document.getElementById("donorAvailability").value = donor.availability;

    const heading = document.querySelector(".modal-heading h2");

    if (heading) {
        heading.textContent = "Edit Donor";
    }

    document.getElementById("donorModal").classList.add("show");

}


// ===============================
// UPDATE DONOR
// ===============================

const donorForm = document.getElementById("donorForm");

if (donorForm) {

    donorForm.addEventListener("submit", function(event) {

        event.preventDefault();

        const id = document.getElementById("donorId").value;

        const donorData = {
            name: document.getElementById("donorName").value.trim(),
            blood: document.getElementById("donorBlood").value,
            city: document.getElementById("donorCity").value.trim(),
            phone: document.getElementById("donorPhone").value.trim(),
            availability: document.getElementById("donorAvailability").value
        };

        if (!donorData.name || !donorData.city || !donorData.phone) {
            alert("Please fill in all fields.");
            return;
        }

        if (!id) {
            alert("Please select a donor to edit.");
            return;
        }

        const formData = new URLSearchParams();
        formData.append("name", donorData.name);
        formData.append("blood_group", donorData.blood);
        formData.append("city", donorData.city);
        formData.append("phone", donorData.phone);
        formData.append("availability", donorData.availability);

        fetch("/admin/donor/" + id + "/update", {
            method: "POST",
            body: formData
        }).then(function() {
            window.location.reload();
        });

    });

}


// ===============================
// DELETE DONOR
// ===============================

function deleteDonor(id) {

    const confirmation = confirm(
        "Are you sure you want to delete this donor?"
    );

    if (!confirmation) return;

    fetch("/admin/donor/" + id + "/delete", {
        method: "POST"
    }).then(function() {
        window.location.reload();
    });

}


// ===============================
// INITIALIZE DASHBOARD
// ===============================

document.addEventListener("DOMContentLoaded", function() {

    renderDonors();
    setupPasswordToggles();
    setupPasswordChecklist();

    const registerForm = document.getElementById("registerForm");

    if (registerForm) {

        registerForm.addEventListener("submit", function(event) {

            if (!validateRegistrationForm()) {
                event.preventDefault();
            }

        });

    }

});
