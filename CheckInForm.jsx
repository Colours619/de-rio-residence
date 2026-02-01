// components/CheckInForm.jsx
import React, { useState, useEffect } from 'react';
import {
  Container,
  Paper,
  Typography,
  Stepper,
  Step,
  StepLabel,
  Button,
  Box,
  TextField,
  Grid,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Alert,
  CircularProgress,
  Card,
  CardContent,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Chip
} from '@mui/material';
import {
  PersonAdd,
  Room,
  Description,
  Payment
} from '@mui/icons-material';
import { DatePicker } from '@mui/x-date-pickers/DatePicker';
import { LocalizationProvider } from '@mui/x-date-pickers/LocalizationProvider';
import { AdapterDateFns } from '@mui/x-date-pickers/AdapterDateFns';
import axios from 'axios';
import { API_BASE_URL } from '../config';
import { useNavigate } from 'react-router-dom';

const steps = ['Select Resident', 'Choose Room', 'Agreement Details', 'Payment'];

const CheckInForm = () => {
  const [activeStep, setActiveStep] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [rooms, setRooms] = useState([]);
  const [availableRooms, setAvailableRooms] = useState([]);
  const [residents, setResidents] = useState([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [filteredResidents, setFilteredResidents] = useState([]);
  const navigate = useNavigate();

  // Form state
  const [formData, setFormData] = useState({
    resident_id: '',
    room_id: '',
    start_date: new Date(),
    end_date: new Date(new Date().setFullYear(new Date().getFullYear() + 1)),
    payment_plan: 'SEMESTER',
    selected_resident: null,
    selected_room: null
  });

  useEffect(() => {
    fetchAvailableRooms();
    fetchResidents();
  }, []);

  useEffect(() => {
    if (searchQuery) {
      const filtered = residents.filter(resident =>
        resident.full_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        resident.student_id.toLowerCase().includes(searchQuery.toLowerCase()) ||
        resident.phone_number.includes(searchQuery)
      );
      setFilteredResidents(filtered);
    } else {
      setFilteredResidents(residents.slice(0, 10));
    }
  }, [searchQuery, residents]);

  const fetchAvailableRooms = async () => {
    try {
      const token = localStorage.getItem('token');
      const response = await axios.get(`${API_BASE_URL}/rooms/available/`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setAvailableRooms(response.data);
      setRooms(response.data);
    } catch (error) {
      console.error('Error fetching rooms:', error);
    }
  };

  const fetchResidents = async () => {
    try {
      const token = localStorage.getItem('token');
      const response = await axios.get(`${API_BASE_URL}/residents/`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setResidents(response.data);
      setFilteredResidents(response.data.slice(0, 10));
    } catch (error) {
      console.error('Error fetching residents:', error);
    }
  };

  const handleNext = () => {
    setActiveStep((prevStep) => prevStep + 1);
  };

  const handleBack = () => {
    setActiveStep((prevStep) => prevStep - 1);
  };

  const handleResidentSelect = (resident) => {
    setFormData({
      ...formData,
      resident_id: resident.id,
      selected_resident: resident
    });
    handleNext();
  };

  const handleRoomSelect = (room) => {
    setFormData({
      ...formData,
      room_id: room.id,
      selected_room: room
    });
    handleNext();
  };

  const handleSubmit = async () => {
    setLoading(true);
    setError('');
    setSuccess('');

    try {
      const token = localStorage.getItem('token');
      const response = await axios.post(
        `${API_BASE_URL}/residents/${formData.resident_id}/check_in/`,
        {
          room_id: formData.room_id,
          start_date: formData.start_date.toISOString().split('T')[0],
          end_date: formData.end_date.toISOString().split('T')[0],
          payment_plan: formData.payment_plan
        },
        {
          headers: { Authorization: `Bearer ${token}` }
        }
      );

      setSuccess('Resident checked in successfully!');
      setTimeout(() => {
        navigate('/dashboard');
      }, 2000);
    } catch (error) {
      setError(error.response?.data?.error || 'An error occurred');
    } finally {
      setLoading(false);
    }
  };

  const renderStepContent = (step) => {
    switch (step) {
      case 0:
        return (
          <Box>
            <TextField
              fullWidth
              label="Search Resident"
              variant="outlined"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              sx={{ mb: 3 }}
              placeholder="Search by name, student ID, or phone number"
            />
            <TableContainer component={Paper} variant="outlined">
              <Table>
                <TableHead>
                  <TableRow>
                    <TableCell>Name</TableCell>
                    <TableCell>Student ID</TableCell>
                    <TableCell>Phone</TableCell>
                    <TableCell>University</TableCell>
                    <TableCell>Action</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {filteredResidents.map((resident) => (
                    <TableRow key={resident.id}>
                      <TableCell>{resident.full_name}</TableCell>
                      <TableCell>{resident.student_id}</TableCell>
                      <TableCell>{resident.phone_number}</TableCell>
                      <TableCell>{resident.university}</TableCell>
                      <TableCell>
                        <Button
                          variant="outlined"
                          size="small"
                          onClick={() => handleResidentSelect(resident)}
                          disabled={resident.current_room !== null}
                        >
                          {resident.current_room ? 'Already Checked In' : 'Select'}
                        </Button>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </TableContainer>
          </Box>
        );

      case 1:
        return (
          <Box>
            <Typography variant="h6" gutterBottom>
              Available Rooms
            </Typography>
            <Grid container spacing={2}>
              {availableRooms.map((room) => (
                <Grid item xs={12} sm={6} md={4} key={room.id}>
                  <Card 
                    variant="outlined"
                    sx={{
                      cursor: 'pointer',
                      borderColor: formData.room_id === room.id ? 'primary.main' : 'divider',
                      '&:hover': { borderColor: 'primary.main' }
                    }}
                    onClick={() => handleRoomSelect(room)}
                  >
                    <CardContent>
                      <Typography variant="h6" gutterBottom>
                        Room {room.room_number}
                      </Typography>
                      <Box display="flex" justifyContent="space-between" mb={1}>
                        <Typography variant="body2" color="textSecondary">
                          Type:
                        </Typography>
                        <Chip label={room.room_type} size="small" />
                      </Box>
                      <Box display="flex" justifyContent="space-between" mb={1}>
                        <Typography variant="body2" color="textSecondary">
                          Floor:
                        </Typography>
                        <Typography variant="body2">{room.floor}</Typography>
                      </Box>
                      <Box display="flex" justifyContent="space-between" mb={1}>
                        <Typography variant="body2" color="textSecondary">
                          Rate:
                        </Typography>
                        <Typography variant="body2" fontWeight="bold">
                          GHS {room.monthly_rate}/month
                        </Typography>
                      </Box>
                      <Box display="flex" justifyContent="space-between">
                        <Typography variant="body2" color="textSecondary">
                          Status:
                        </Typography>
                        <Chip 
                          label={room.status}
                          size="small"
                          color={room.is_available ? 'success' : 'error'}
                        />
                      </Box>
                    </CardContent>
                  </Card>
                </Grid>
              ))}
            </Grid>
          </Box>
        );

      case 2:
        return (
          <Box>
            <Grid container spacing={3}>
              <Grid item xs={12} md={6}>
                <LocalizationProvider dateAdapter={AdapterDateFns}>
                  <DatePicker
                    label="Start Date"
                    value={formData.start_date}
                    onChange={(date) => setFormData({ ...formData, start_date: date })}
                    renderInput={(params) => <TextField {...params} fullWidth />}
                  />
                </LocalizationProvider>
              </Grid>
              <Grid item xs={12} md={6}>
                <LocalizationProvider dateAdapter={AdapterDateFns}>
                  <DatePicker
                    label="End Date"
                    value={formData.end_date}
                    onChange={(date) => setFormData({ ...formData, end_date: date })}
                    renderInput={(params) => <TextField {...params} fullWidth />}
                  />
                </LocalizationProvider>
              </Grid>
              <Grid item xs={12}>
                <FormControl fullWidth>
                  <InputLabel>Payment Plan</InputLabel>
                  <Select
                    value={formData.payment_plan}
                    label="Payment Plan"
                    onChange={(e) => setFormData({ ...formData, payment_plan: e.target.value })}
                  >
                    <MenuItem value="MONTHLY">Monthly</MenuItem>
                    <MenuItem value="SEMESTER">Full Semester</MenuItem>
                    <MenuItem value="QUARTERLY">Quarterly</MenuItem>
                  </Select>
                </FormControl>
              </Grid>
              <Grid item xs={12}>
                <Paper sx={{ p: 2, bgcolor: 'background.default' }}>
                  <Typography variant="subtitle1" gutterBottom>
                    Agreement Summary
                  </Typography>
                  <Box display="flex" justifyContent="space-between" mb={1}>
                    <Typography variant="body2">Resident:</Typography>
                    <Typography variant="body2">{formData.selected_resident?.full_name}</Typography>
                  </Box>
                  <Box display="flex" justifyContent="space-between" mb={1}>
                    <Typography variant="body2">Room:</Typography>
                    <Typography variant="body2">Room {formData.selected_room?.room_number}</Typography>
                  </Box>
                  <Box display="flex" justifyContent="space-between" mb={1}>
                    <Typography variant="body2">Monthly Rate:</Typography>
                    <Typography variant="body2">
                      GHS {formData.selected_room?.monthly_rate}
                    </Typography>
                  </Box>
                  <Box display="flex" justifyContent="space-between">
                    <Typography variant="body2">Duration:</Typography>
                    <Typography variant="body2">
                      {Math.ceil((formData.end_date - formData.start_date) / (1000 * 60 * 60 * 24))} days
                    </Typography>
                  </Box>
                </Paper>
              </Grid>
            </Grid>
          </Box>
        );

      case 3:
        return (
          <Box>
            <Typography variant="h6" gutterBottom>
              Payment Information
            </Typography>
            <Alert severity="info" sx={{ mb: 3 }}>
              Initial payment will be recorded automatically. Receipt will be generated upon payment confirmation.
            </Alert>
            <Paper sx={{ p: 2 }}>
              <Typography variant="subtitle1" gutterBottom>
                Payment Summary
              </Typography>
              <Box display="flex" justifyContent="space-between" mb={1}>
                <Typography>First Month Rent:</Typography>
                <Typography fontWeight="bold">
                  GHS {formData.selected_room?.monthly_rate}
                </Typography>
              </Box>
              <Box display="flex" justifyContent="space-between" mb={1}>
                <Typography>Security Deposit:</Typography>
                <Typography fontWeight="bold">GHS 500.00</Typography>
              </Box>
              <Box display="flex" justifyContent="space-between" mb={2}>
                <Typography>Total Due:</Typography>
                <Typography variant="h6" color="primary">
                  GHS {(parseFloat(formData.selected_room?.monthly_rate || 0) + 500).toFixed(2)}
                </Typography>
              </Box>
              <Typography variant="body2" color="textSecondary">
                Payment can be made via bank transfer, mobile money, or cash at the front desk.
              </Typography>
            </Paper>
          </Box>
        );

      default:
        return null;
    }
  };

  return (
    <Container maxWidth="lg" sx={{ mt: 4, mb: 4 }}>
      <Paper sx={{ p: 3 }}>
        <Typography variant="h4" gutterBottom>
          Check-in Resident
        </Typography>
        
        <Stepper activeStep={activeStep} sx={{ mb: 4 }}>
          {steps.map((label) => (
            <Step key={label}>
              <StepLabel>{label}</StepLabel>
            </Step>
          ))}
        </Stepper>

        {error && (
          <Alert severity="error" sx={{ mb: 2 }}>
            {error}
          </Alert>
        )}

        {success && (
          <Alert severity="success" sx={{ mb: 2 }}>
            {success}
          </Alert>
        )}

        {renderStepContent(activeStep)}

        <Box sx={{ display: 'flex', justifyContent: 'space-between', mt: 4 }}>
          <Button
            disabled={activeStep === 0}
            onClick={handleBack}
          >
            Back
          </Button>
          <Box>
            {activeStep === steps.length - 1 ? (
              <Button
                variant="contained"
                onClick={handleSubmit}
                disabled={loading}
              >
                {loading ? <CircularProgress size={24} /> : 'Complete Check-in'}
              </Button>
            ) : (
              <Button
                variant="contained"
                onClick={handleNext}
                disabled={activeStep === 1 && !formData.room_id}
              >
                Next
              </Button>
            )}
          </Box>
        </Box>
      </Paper>
    </Container>
  );
};

export default CheckInForm;